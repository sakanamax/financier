package com.handydev.main.googledrive

import android.content.ContextWrapper
import com.google.api.client.http.HttpTransport
import com.google.api.client.http.LowLevelHttpRequest
import com.google.api.client.http.LowLevelHttpResponse
import com.google.api.client.json.gson.GsonFactory
import com.google.api.services.drive.Drive
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.IOException
import java.io.InputStream

// ==============================================================================
// GoogleDriveClient 雲端備份上傳單元測試
// ==============================================================================
// 目的：驗證 GoogleDriveClient.uploadFile 與 createFile 能真實送出備份檔案位元組（防止 0-byte 空檔回歸），並正確傳遞連線與網路錯誤。
// 原因：透過自訂 RecordingHttpTransport 攔截真實 Google Drive SDK 封裝出的底層 HTTP 請求，不 mock 被測試的業務邏輯本身。
class GoogleDriveClientTest {

    @get:Rule
    val tempFolder = TemporaryFolder()

    @Test
    fun uploadFile_sendsNonEmptyBackupBytesToDrive_whenValidBackupFileProvided() {
        // Arrange
        val expectedContent = "PACKAGE:com.handydev.financier\nVERSION_CODE:226\n#START\nentity:account\n#END\n"
        val expectedBytes = expectedContent.toByteArray(Charsets.UTF_8)
        val backupFile = tempFolder.newFile("20261202_233000.backup")
        backupFile.writeBytes(expectedBytes)

        val transport = RecordingHttpTransport()
        val drive = Drive.Builder(transport, GsonFactory.getDefaultInstance(), null)
            .setApplicationName("Financier-Test")
            .build()
        val client = GoogleDriveClient(
            context = ContextWrapper(null),
            driveService = drive,
            appFolderId = "folder-test-001",
            registerEventBus = false,
            allowDefaultConnect = false
        )

        // Act
        client.uploadFile(backupFile)

        // Assert
        assertTrue("應至少發出建立檔案與寫入檔案內容請求", transport.recordedRequests.size >= 2)
        val mediaUploadRequest = transport.recordedRequests.last { it.url.contains("/upload/drive/v3/files/created-file-id") }
        assertTrue("實際送出的備份內容不可為 0 byte 空檔", mediaUploadRequest.bodyBytes.isNotEmpty())
        assertArrayEquals("上傳的位元組必須與本地備份檔完全一致", expectedBytes, mediaUploadRequest.bodyBytes)
    }

    @Test
    fun uploadFile_completesWithoutCrash_whenLocalBackupFileIsZeroByteBoundary() {
        // Arrange
        val emptyBackupFile = tempFolder.newFile("empty_boundary.backup")
        emptyBackupFile.writeBytes(ByteArray(0))

        val transport = RecordingHttpTransport()
        val drive = Drive.Builder(transport, GsonFactory.getDefaultInstance(), null)
            .setApplicationName("Financier-Test")
            .build()
        val client = GoogleDriveClient(
            context = ContextWrapper(null),
            driveService = drive,
            appFolderId = "folder-test-001",
            registerEventBus = false,
            allowDefaultConnect = false
        )

        // Act
        client.uploadFile(emptyBackupFile)

        // Assert
        val createRequest = transport.recordedRequests.first()
        assertTrue("應先呼叫 Drive files create 端點", createRequest.url.contains("/drive/v3/files"))
        val uploadRequests = transport.recordedRequests.filter { it.url.contains("/upload/drive/v3/files/created-file-id") }
        assertTrue("0 byte 邊界檔案仍應走完上傳更新請求", uploadRequests.isNotEmpty())
        assertEquals("0 byte 邊界檔案送出長度應為 0", 0, uploadRequests.last().bodyBytes.size)
    }

    @Test
    fun createFile_returnsFalse_whenDriveServiceOrFolderIdIsMissing() {
        // Arrange
        val clientWithoutFolder = GoogleDriveClient(
            context = ContextWrapper(null),
            driveService = null,
            appFolderId = null,
            registerEventBus = false,
            allowDefaultConnect = false
        )

        // Act
        val created = clientWithoutFolder.createFile("20261202.backup", "data".toByteArray(Charsets.UTF_8))

        // Assert
        assertFalse("缺少 Drive 連線或資料夾 ID 時，createFile 必須回傳 false", created)
    }

    @Test
    fun uploadFile_propagatesIOException_whenDriveNetworkFailsDuringUpload() {
        // Arrange
        val backupFile = tempFolder.newFile("network_fail.backup")
        backupFile.writeText("backup-payload")

        val failingTransport = RecordingHttpTransport(
            failureOnRequest = IOException("Simulated Drive upload socket timeout")
        )
        val drive = Drive.Builder(failingTransport, GsonFactory.getDefaultInstance(), null)
            .setApplicationName("Financier-Test")
            .build()
        val client = GoogleDriveClient(
            context = ContextWrapper(null),
            driveService = drive,
            appFolderId = "folder-test-001",
            registerEventBus = false,
            allowDefaultConnect = false
        )

        // Act & Assert
        try {
            client.uploadFile(backupFile)
            fail("當 Drive API 發生 IOException 時，uploadFile 應向外拋出例外而非靜默忽略")
        } catch (expected: IOException) {
            assertTrue(expected.message!!.contains("Simulated Drive upload socket timeout"))
        }
    }

    @Test
    fun uploadFile_throwsException_whenDriveConnectionCannotBeEstablished() {
        // Arrange
        val backupFile = tempFolder.newFile("disconnected.backup")
        backupFile.writeText("backup-payload")

        val disconnectedClient = GoogleDriveClient(
            context = ContextWrapper(null),
            driveService = null,
            appFolderId = null,
            registerEventBus = false,
            allowDefaultConnect = false
        )

        // Act & Assert
        try {
            disconnectedClient.uploadFile(backupFile)
            fail("當無法連線至 Google Drive 時，uploadFile 必須拋出例外通知同步流程失敗")
        } catch (expected: Exception) {
            assertEquals("Failed to connect to Google Drive", expected.message)
        }
    }

    // ── 測試專用底層 HTTP 攔截器（相容 Google Drive Resumable 與一般上傳協定） ──
    private data class RecordedHttpCall(
        val method: String,
        val url: String,
        val bodyBytes: ByteArray
    )

    private class RecordingHttpTransport(
        private val failureOnRequest: IOException? = null
    ) : HttpTransport() {

        val recordedRequests = mutableListOf<RecordedHttpCall>()

        override fun buildRequest(method: String, url: String): LowLevelHttpRequest {
            return object : LowLevelHttpRequest() {
                private val requestHeaders = mutableMapOf<String, String>()

                override fun addHeader(name: String, value: String) {
                    requestHeaders[name] = value
                }

                override fun execute(): LowLevelHttpResponse {
                    failureOnRequest?.let { throw it }

                    val baos = ByteArrayOutputStream()
                    streamingContent?.writeTo(baos)
                    val capturedBytes = baos.toByteArray()
                    recordedRequests.add(RecordedHttpCall(method, url, capturedBytes))

                    val isResumableInit = url.contains("uploadType=resumable") && !url.contains("upload_id=")
                    val responseHeaders = if (isResumableInit) {
                        listOf(
                            "Content-Type" to "application/json; charset=UTF-8",
                            "Location" to "https://www.googleapis.com/upload/drive/v3/files/created-file-id?uploadType=resumable&upload_id=session-1"
                        )
                    } else {
                        listOf("Content-Type" to "application/json; charset=UTF-8")
                    }

                    val responseJson = """{"id":"created-file-id","name":"test.backup"}"""
                    val responseBytes = responseJson.toByteArray(Charsets.UTF_8)

                    return object : LowLevelHttpResponse() {
                        override fun getContent(): InputStream = ByteArrayInputStream(responseBytes)
                        override fun getContentEncoding(): String? = null
                        override fun getContentLength(): Long = responseBytes.size.toLong()
                        override fun getContentType(): String = "application/json; charset=UTF-8"
                        override fun getStatusLine(): String = "HTTP/1.1 200 OK"
                        override fun getStatusCode(): Int = 200
                        override fun getReasonPhrase(): String = "OK"
                        override fun getHeaderCount(): Int = responseHeaders.size
                        override fun getHeaderName(index: Int): String = responseHeaders[index].first
                        override fun getHeaderValue(index: Int): String = responseHeaders[index].second
                    }
                }
            }
        }
    }
}
