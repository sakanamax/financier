package com.handydev.main.googledrive

import com.google.api.client.http.HttpTransport
import com.google.api.client.http.LowLevelHttpRequest
import com.google.api.client.http.LowLevelHttpResponse
import com.google.api.client.json.gson.GsonFactory
import com.google.api.services.drive.Drive
import com.google.api.services.drive.model.File
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.IOException
import java.io.InputStream
import java.net.URLDecoder
import java.util.zip.GZIPInputStream

// ==============================================================================
// DriveExtensions 資料夾查詢與重用單元測試（Issue #7 回歸防護）
// ==============================================================================
// 目的：驗證 fetchOrCreateAppFolder 能正確遍歷 folderList.files 重用既有資料夾、排除垃圾桶項目，並在無相符資料夾時才建立新資料夾。
// 原因：舊版對 FileList（GenericJson Map）直接迴圈且誤取 files[0].id，導致每次備份皆重複建立新資料夾（handydevcom/financier#7）。
class DriveExtensionsTest {

    @Test
    fun fetchOrCreateAppFolder_reusesMatchingFolderIdWithoutCreatingDuplicate_whenMatchingFolderExistsSecondInList() {
        // Arrange
        val listResponseJson = """
            {
              "files": [
                {"id": "other-folder-001", "name": "archive_docs"},
                {"id": "target-folder-002", "name": "financial_docs"}
              ]
            }
        """.trimIndent()
        val transport = FolderHttpTransport(listResponseJson = listResponseJson)
        val drive = Drive.Builder(transport, GsonFactory.getDefaultInstance(), null)
            .setApplicationName("Financier-Test")
            .build()

        // Act
        val folderId = drive.fetchOrCreateAppFolder("financial_docs")

        // Assert
        assertEquals("應回傳名稱相符的第 2 筆資料夾 ID，而非 files[0].id 或新建資料夾", "target-folder-002", folderId)
        assertEquals("既有同名資料夾存在時，只應發出 1 次 GET 查詢請求，不得發出 POST 建立請求", 1, transport.recordedRequests.size)
        assertEquals("GET", transport.recordedRequests[0].method)
        val decodedUrl = URLDecoder.decode(transport.recordedRequests[0].url, "UTF-8")
        assertTrue("查詢條件必須排除垃圾桶資料夾（trashed = false）", decodedUrl.contains("trashed = false"))
    }

    @Test
    fun fetchOrCreateAppFolder_createsAndReturnsNewFolderId_whenTargetFolderDoesNotExist() {
        // Arrange
        val listResponseJson = """
            {
              "files": [
                {"id": "other-folder-001", "name": "unrelated_folder"}
              ]
            }
        """.trimIndent()
        val transport = FolderHttpTransport(
            listResponseJson = listResponseJson,
            createdFolderId = "newly-created-folder-999"
        )
        val drive = Drive.Builder(transport, GsonFactory.getDefaultInstance(), null)
            .setApplicationName("Financier-Test")
            .build()

        // Act
        val folderId = drive.fetchOrCreateAppFolder("financial_docs")

        // Assert
        assertEquals("無同名資料夾時應建立並回傳新資料夾 ID", "newly-created-folder-999", folderId)
        assertEquals("應依序執行 1 次 GET 查詢與 1 次 POST 建立請求", 2, transport.recordedRequests.size)
        assertEquals("GET", transport.recordedRequests[0].method)
        assertEquals("POST", transport.recordedRequests[1].method)
        val createBody = String(transport.recordedRequests[1].bodyBytes, Charsets.UTF_8)
        val createdMetadata = GsonFactory.getDefaultInstance().fromString(createBody, File::class.java)
        assertEquals("建立請求應帶入目標資料夾名稱", "financial_docs", createdMetadata.name)
        assertEquals("建立請求應指定 Drive folder mimeType", "application/vnd.google-apps.folder", createdMetadata.mimeType)
    }

    @Test
    fun fetchOrCreateAppFolder_createsNewFolderWithoutNpe_whenDriveReturnsEmptyJsonWithoutFilesArray() {
        // Arrange
        val transport = FolderHttpTransport(
            listResponseJson = "{}",
            createdFolderId = "created-from-empty-001"
        )
        val drive = Drive.Builder(transport, GsonFactory.getDefaultInstance(), null)
            .setApplicationName("Financier-Test")
            .build()

        // Act
        val folderId = drive.fetchOrCreateAppFolder("financial_docs")

        // Assert
        assertEquals("當 API 回傳無 files 陣列之空 JSON 邊界狀況時，不應拋出 NPE 且應建立新資料夾", "created-from-empty-001", folderId)
        assertFalse(transport.recordedRequests.isEmpty())
    }

    @Test
    fun fetchOrCreateAppFolder_propagatesIOException_whenDriveListRequestFails() {
        // Arrange
        val transport = FolderHttpTransport(
            failureOnRequest = IOException("Simulated Drive folder list network error")
        )
        val drive = Drive.Builder(transport, GsonFactory.getDefaultInstance(), null)
            .setApplicationName("Financier-Test")
            .build()

        // Act & Assert
        try {
            drive.fetchOrCreateAppFolder("financial_docs")
            fail("當查詢雲端資料夾發生網路錯誤時，應向上拋出 IOException")
        } catch (expected: IOException) {
            assertTrue(expected.message!!.contains("Simulated Drive folder list network error"))
        }
    }

    // ── 測試專用底層 HTTP 攔截器（區分 GET files.list 與 POST files.create） ──
    private data class RecordedHttpCall(
        val method: String,
        val url: String,
        val bodyBytes: ByteArray
    )

    private class FolderHttpTransport(
        private val listResponseJson: String = """{"files":[]}""",
        private val createdFolderId: String = "created-folder-default",
        private val failureOnRequest: IOException? = null
    ) : HttpTransport() {

        val recordedRequests = mutableListOf<RecordedHttpCall>()

        override fun buildRequest(method: String, url: String): LowLevelHttpRequest {
            return object : LowLevelHttpRequest() {
                override fun addHeader(name: String, value: String) = Unit

                override fun execute(): LowLevelHttpResponse {
                    failureOnRequest?.let { throw it }

                    val baos = ByteArrayOutputStream()
                    streamingContent?.writeTo(baos)
                    val rawBytes = baos.toByteArray()
                    val isGzip = contentEncoding?.equals("gzip", ignoreCase = true) == true ||
                        (rawBytes.size >= 2 && rawBytes[0] == 0x1f.toByte() && rawBytes[1] == 0x8b.toByte())
                    val decodedBytes = if (isGzip) {
                        GZIPInputStream(ByteArrayInputStream(rawBytes)).readBytes()
                    } else {
                        rawBytes
                    }
                    recordedRequests.add(RecordedHttpCall(method, url, decodedBytes))

                    val responseJson = if (method == "GET") {
                        listResponseJson
                    } else {
                        """{"id":"$createdFolderId"}"""
                    }
                    val responseBytes = responseJson.toByteArray(Charsets.UTF_8)

                    return object : LowLevelHttpResponse() {
                        override fun getContent(): InputStream = ByteArrayInputStream(responseBytes)
                        override fun getContentEncoding(): String? = null
                        override fun getContentLength(): Long = responseBytes.size.toLong()
                        override fun getContentType(): String = "application/json; charset=UTF-8"
                        override fun getStatusLine(): String = "HTTP/1.1 200 OK"
                        override fun getStatusCode(): Int = 200
                        override fun getReasonPhrase(): String = "OK"
                        override fun getHeaderCount(): Int = 1
                        override fun getHeaderName(index: Int): String = "Content-Type"
                        override fun getHeaderValue(index: Int): String = "application/json; charset=UTF-8"
                    }
                }
            }
        }
    }
}
