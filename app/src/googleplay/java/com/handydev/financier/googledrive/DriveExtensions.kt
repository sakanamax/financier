package com.handydev.main.googledrive

/*
 * Copyright 2019 Google LLC
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

import com.google.api.client.http.ByteArrayContent
import com.google.api.services.drive.Drive
import com.google.api.services.drive.DriveRequest
import com.google.api.services.drive.model.File
import com.google.api.services.drive.model.FileList
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.apache.http.Consts
import org.apache.http.entity.ContentType

suspend fun <T> DriveRequest<T>.executeWithCoroutines(): T {
    return withContext(Dispatchers.IO) {
        execute()
    }
}

/**
 * Calls the Drive API to see if your app has a folder already, and if not creates one.
 *
 * @return the fetched folderId if existed or the newly created folderId
 */
fun Drive.fetchOrCreateAppFolder(folderName: String): String {
    // ── 1. 查詢並重用同名備份資料夾（修復 Issue #7） ──
    // 目的：若雲端硬碟已存在同名且未進垃圾桶的備份資料夾，直接回傳該筆資料夾 ID，避免每次備份重複建立同名資料夾。
    // 原因：舊版誤寫 `for (folder in folderList)` 迭代 GenericJson Map 而非 `folderList.files`，且命中時誤取 `files[0].id`，導致永遠判定不存在或取錯 ID。
    val existingFolderId = getAppFolder().files
            ?.firstOrNull { it.name == folderName }
            ?.id
    if (!existingFolderId.isNullOrEmpty()) {
        return existingFolderId
    }

    // ── 2. 無既有同名資料夾時建立新資料夾 ──
    val fileMetadata = File().apply {
        name = folderName
        mimeType = DriveContentType.DRIVE_FOLDER.mimeType
    }
    return files().create(fileMetadata)
            .setFields("id")
            .execute()
            .id
}

/**
 * Creates a text file in the user's Drive, in the application's folder and returns its file ID.
 * Mime type is text files only for this sample, change for your use case
 *
 * @return newly created fileId
 */
fun Drive.createFile(folderId: String, fileName: String): String {
    val metadata = File().apply {
        parents = listOf(folderId)
        mimeType = ContentType.TEXT_PLAIN.mimeType
        name = fileName
    }
    return files()
            .create(metadata)
            .execute()
            .id
}

/**
 * Opens the file identified by the given [fileId] and returns a [Pair] of its name and contents.
 */
fun Drive.readFile(fileId: String): ByteArray? {
    // Retrieve the metadata as a File object.
    val metadata = files().get(fileId).execute()
    val name = metadata.name

    // Stream the file contents to a String.

    val content = files().get(fileId).executeMediaAsInputStream()
            ?.readBytes()
    return content
}

/**
 * Updates the file identified by [fileId] with the given [name] and [content].
 */
suspend fun Drive.saveFile(fileId: String, name: String, content: String) {
    // Create a File containing any metadata changes.
    val metadata = File().setName(name)

    val contentStream = ByteArrayContent.fromString(ContentType.TEXT_PLAIN.mimeType, content)

    // Update the metadata and contents.
    files().update(fileId, metadata, contentStream).executeWithCoroutines()
}

fun Drive.saveFile(fileId: String, name: String, content: ByteArray) {
    // Create a File containing any metadata changes.
    val metadata = File().setName(name)

    val contentStream = ByteArrayContent(null, content)

    // Update the metadata and contents.
    files().update(fileId, metadata, contentStream).execute()
}

/**
 * Returns a [FileList] containing all the visible files in the user's My Drive.
 *
 * The returned list will only contain files visible to this app, i.e. those which were
 * created by this app.
 */
fun Drive.getAllFiles(): FileList {
    return files().list().setSpaces("drive").execute()
}

/**
 * Returns a [FileList] containing the folder associated with the app.
 *
 * The returned list will only contain folders created by the app, which in best practice should
 * only be 1 unless you need nested folders.
 */
fun Drive.getAppFolder(): FileList {
    // ── 排除垃圾桶內之舊資料夾 ──
    // 目的：僅查詢未移至垃圾桶（trashed = false）的雲端資料夾。
    // 原因：Drive API v3 預設會一併回傳垃圾桶項目；若使用者刪除先前重複產生的資料夾但未清空垃圾桶，未加過濾會將新備份誤傳入垃圾桶。
    return files().list()
            .setSpaces("drive")
            .setQ("mimeType = '${DriveContentType.DRIVE_FOLDER.mimeType}' and trashed = false")
            .execute()
}

fun FileList.getFirst(): File = files[0]

object DriveContentType {
    val DRIVE_FOLDER = ContentType.create(
            "application/vnd.google-apps.folder",
            Consts.ISO_8859_1
    )
}