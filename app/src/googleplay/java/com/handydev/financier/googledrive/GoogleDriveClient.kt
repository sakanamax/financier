package com.handydev.main.googledrive

import android.accounts.Account
import android.content.Context
import com.google.api.client.extensions.android.http.AndroidHttp
import com.google.api.client.googleapis.extensions.android.gms.auth.GoogleAccountCredential
import com.google.api.client.json.gson.GsonFactory
import com.google.api.services.drive.Drive
import com.google.api.services.drive.DriveScopes
import com.google.api.services.drive.model.FileList
import com.handydev.financier.R
import com.handydev.financier.backup.DatabaseExport
import com.handydev.financier.backup.DatabaseImport
import com.handydev.financier.db.DatabaseAdapter
import com.handydev.financier.db.DatabaseAdapter_
import com.handydev.financier.export.ImportExportException
import com.handydev.financier.export.drive.*
import com.handydev.financier.utils.MyPreferences
import org.greenrobot.eventbus.EventBus
import org.greenrobot.eventbus.Subscribe
import org.greenrobot.eventbus.ThreadMode
import java.io.ByteArrayInputStream
import java.io.File

class GoogleDriveClient internal constructor(
    var context: Context,
    private var driveService: Drive? = null,
    private var appFolderId: String? = null,
    dbInitializer: (() -> DatabaseAdapter)? = null,
    registerEventBus: Boolean = true,
    private val allowDefaultConnect: Boolean = true
) {
    // ── 可測試性接縫（Seam）設計說明 ──
    // 目的：保留原有單參數公開建構子供正式環境（如 FinancierApp）呼叫，同時開放 internal 建構子供單元測試注入假 Drive 傳輸層。
    // 原因：舊版建構時直接觸發 AndroidAnnotations 單例與 EventBus 註冊，並在 connect() 硬編碼 GoogleAccountCredential，導致無實機環境無法單測。
    constructor(context: Context) : this(
        context = context,
        driveService = null,
        appFolderId = null,
        dbInitializer = { DatabaseAdapter_.getInstance_(context) },
        registerEventBus = true,
        allowDefaultConnect = true
    )

    var account: Account? = null

    val db: DatabaseAdapter by lazy {
        dbInitializer?.invoke() ?: DatabaseAdapter_.getInstance_(context)
    }

    init {
        if (registerEventBus) {
            EventBus.getDefault().register(this)
        }
    }

    private fun connect() : Boolean {
        if (driveService == null) {
            if (!allowDefaultConnect) {
                return false
            }
            val credential = GoogleAccountCredential.usingOAuth2(
                    context,
                    listOf(
                            DriveScopes.DRIVE_FILE,
                            DriveScopes.DRIVE_APPDATA
                    )
            )
            credential.selectedAccount = account
            driveService = Drive.Builder(
                    AndroidHttp.newCompatibleTransport(),
                    GsonFactory(),
                    credential
            ).setApplicationName("Financier")
                    .build()
            if(driveService == null) {
                return false
            }
            appFolderId = driveService!!.fetchOrCreateAppFolder(getDriveFolderName())
        }
        if (driveService != null && appFolderId == null) {
            appFolderId = driveService!!.fetchOrCreateAppFolder(getDriveFolderName())
        }
        return driveService != null && appFolderId != null
    }

    private fun getDriveFolderName(): String {
        val folder = MyPreferences.getBackupFolder(context)
        if(!(folder != null && folder.isNotEmpty())) {
            throw ImportExportException(R.string.gdocs_folder_not_configured)
        }
        return folder
    }


    @Subscribe(threadMode = ThreadMode.BACKGROUND)
    fun doBackup(event: DoDriveBackup) {
        val export = DatabaseExport(context, db.db(), true)
        try {
            if(connect()) {
                val fileName = export.generateFilename()
                val bytes = export.generateBackupBytes()
                val status = createFile(fileName, bytes);
                if (status) {
                    handleSuccess(fileName);
                } else {
                    handleFailure(status);
                }
            } else {
                handleFailure(false)
            }
        } catch(_: Exception) {
            handleFailure(false)
        }
    }

    @Subscribe(threadMode = ThreadMode.BACKGROUND)
    fun listFiles(event: DoDriveListFiles) {
        try {
            if(connect()) {
                val list = driveService?.getAllFiles()
                if(list != null) {
                    handleSuccess(list)
                } else {
                    handleFailure(false)
                }
            } else {
                handleFailure(false)
            }
        } catch(_: Exception) {
            handleFailure(false)
        }
    }

    @Subscribe(threadMode = ThreadMode.BACKGROUND)
    fun doRestore(event: DoDriveRestore) {
        try {
            if (connect()) {
                val fileContents = driveService?.readFile(event.file.id)
                if(fileContents != null) {
                    try {
                        val inputStream = ByteArrayInputStream(fileContents)
                        DatabaseImport(context, db, inputStream).importDatabase()
                        EventBus.getDefault().post(DriveRestoreSuccess())
                    } finally {
                    }
                } else {
                    handleFailure(false)
                }
            } else {
                handleFailure(false)
            }
        } catch(_: Exception) {
            handleFailure(false)
        }
    }


    fun createFile(name: String, contents: ByteArray): Boolean {
        if(driveService == null || appFolderId == null) {
            return false
        }
        val fileId = driveService?.createFile(appFolderId!!, name)
        if(fileId == null) {
            return false
        }
        driveService!!.saveFile(fileId, name, contents)
        return true
    }

    fun handleFailure(status: Boolean) {
        EventBus.getDefault().post(DriveBackupFailure());
    }

    fun handleSuccess(fileName: String) {
        EventBus.getDefault().post(DriveBackupSuccess(fileName));
    }

    fun handleSuccess(files: FileList) {
        EventBus.getDefault().post(DriveFileList(files))
    }


    fun uploadFile(file: File) {
        // ── 上傳本地檔案至 Google Drive ──
        // 目的：讀取本地檔案內容並透過 Google Drive API 上傳至雲端。
        // 原因：原本此方法實作為空，導致上傳的備份檔都是 0 bytes 的空檔案，因此必須補上讀取 bytes 與上傳的邏輯。
        // 注意：此處使用 readBytes() 會將完整檔案讀入記憶體，目前備份檔不大，但若未來檔案過大需注意 OOM 風險。
        if (connect()) {
            val bytes = file.readBytes()
            val status = createFile(file.name, bytes)
            if (!status) {
                throw ImportExportException(R.string.dropbox_error)
            }
        } else {
            throw Exception("Failed to connect to Google Drive")
        }
    }
}