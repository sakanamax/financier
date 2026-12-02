/*
 * Copyright (c) 2012 Denis Solonenko.
 * All rights reserved. This program and the accompanying materials
 * are made available under the terms of the GNU Public License v2.0
 * which accompanies this distribution, and is available at
 * http://www.gnu.org/licenses/old-licenses/gpl-2.0.html
 */

package com.handydev.financier.export.dropbox;

import android.content.Context;
import android.util.Log;

import com.dropbox.core.DbxException;
import com.dropbox.core.DbxRequestConfig;
import com.dropbox.core.android.Auth;
import com.dropbox.core.http.OkHttp3Requestor;
import com.dropbox.core.oauth.DbxCredential;
import com.dropbox.core.util.IOUtil;
import com.dropbox.core.v2.DbxClientV2;
import com.dropbox.core.v2.files.FileMetadata;
import com.dropbox.core.v2.files.ListFolderResult;
import com.dropbox.core.v2.files.Metadata;
import com.dropbox.core.v2.files.WriteMode;

import com.handydev.financier.R;
import com.handydev.financier.export.ImportExportException;
import com.handydev.financier.utils.MyPreferences;

import java.io.File;
import java.io.FileInputStream;
import java.io.InputStream;
import java.util.*;

public class Dropbox {

    static final String APP_KEY = "30hmhyk6llupt3j";

    // ── 可測試性接縫（Seam）介面定義 ──
    // 目的：將靜態 Android SDK 呼叫（Auth.startOAuth2PKCE、MyPreferences）封裝為套件可見介面。
    // 原因：正式環境維持 100% 原有行為，單元測試則可在純 JVM 環境驗證 PKCE 啟動參數與授權狀態流轉。
    interface PkceAuthStarter {
        void start(Context context, String appKey, DbxRequestConfig requestConfig);
    }

    interface CredentialSupplier {
        DbxCredential get();
    }

    interface TokenStore {
        String getToken();
        void saveToken(String token);
        void removeToken();
    }

    private final Context context;
    private final PkceAuthStarter authStarter;
    private final CredentialSupplier credentialSupplier;
    private final TokenStore tokenStore;

    private boolean startedAuth = false;
    private DbxClientV2 dropboxClient;

    public Dropbox(Context context) {
        this(
                context,
                new PkceAuthStarter() {
                    @Override
                    public void start(Context ctx, String appKey, DbxRequestConfig requestConfig) {
                        Auth.startOAuth2PKCE(ctx, appKey, requestConfig);
                    }
                },
                new CredentialSupplier() {
                    @Override
                    public DbxCredential get() {
                        return Auth.getDbxCredential();
                    }
                },
                new TokenStore() {
                    @Override
                    public String getToken() {
                        return MyPreferences.getDropboxAuthToken(context);
                    }

                    @Override
                    public void saveToken(String token) {
                        MyPreferences.storeDropboxKeys(context, token);
                    }

                    @Override
                    public void removeToken() {
                        MyPreferences.removeDropboxKeys(context);
                    }
                },
                null
        );
    }

    Dropbox(
            Context context,
            PkceAuthStarter authStarter,
            CredentialSupplier credentialSupplier,
            TokenStore tokenStore,
            DbxClientV2 dropboxClient
    ) {
        this.context = context;
        this.authStarter = authStarter;
        this.credentialSupplier = credentialSupplier;
        this.tokenStore = tokenStore;
        this.dropboxClient = dropboxClient;
    }

    public void startAuth() {
        startedAuth = true;
        DbxRequestConfig requestConfig = DbxRequestConfig.newBuilder("Financier")
                .withHttpRequestor(new OkHttp3Requestor(OkHttp3Requestor.defaultOkHttpClient()))
                .build();
        authStarter.start(context, APP_KEY, requestConfig);
    }

    public void completeAuth() {
        try {
            DbxCredential credential = credentialSupplier.get();
            if (startedAuth && credential != null) {
                try {
                    String refreshToken = credential.getRefreshToken();
                    if (refreshToken != null) {
                        tokenStore.saveToken(refreshToken);
                    } else {
                        tokenStore.saveToken(credential.getAccessToken());
                    }
                } catch (IllegalStateException e) {
                    Log.i("Financier", "Error authenticating Dropbox", e);
                }
            }
        } finally {
            startedAuth = false;
        }
    }

    public void deAuth() {
        tokenStore.removeToken();
        if (dropboxClient != null) {
            try {
                dropboxClient.auth().tokenRevoke();
            } catch (DbxException e) {
                Log.e("Financier", "Unable to unlink Dropbox", e);
            }
            dropboxClient = null;
        }
    }

    // ── 判斷 Token 類型並建立憑證 ──
    // 目的：根據儲存的 Token 長度，自動判斷是舊版的 Access Token 還是新版 PKCE 的 Refresh Token。
    // 原因：Dropbox SDK 升級後支援 PKCE，但為了相容舊用戶已儲存的長效 Token，在此利用長度做 fallback 判斷。
    // 注意：此區段涉及使用者 Dropbox 的敏感授權憑證，嚴禁在此處印出 Token 的內容！
    static DbxCredential buildCredentialFromToken(String token) {
        if (token.length() < 50) {
            return new DbxCredential("dummy_token", -1L, token, APP_KEY);
        } else {
            return new DbxCredential(token, -1L, null, APP_KEY);
        }
    }

    private boolean authSession() {
        String token = tokenStore.getToken();
        if (token != null) {
            if (dropboxClient == null) {
                DbxRequestConfig requestConfig = DbxRequestConfig.newBuilder("Financier")
                        .withHttpRequestor(new OkHttp3Requestor(OkHttp3Requestor.defaultOkHttpClient()))
                        .build();
                DbxCredential credential = buildCredentialFromToken(token);
                dropboxClient = new DbxClientV2(requestConfig, credential);
            }
            return true;
        }
        return false;
    }

    public FileMetadata uploadFile(File file) throws Exception {
        if (authSession()) {
            try {
                InputStream is = new FileInputStream(file);
                try {
                    FileMetadata fileMetadata = dropboxClient.files().uploadBuilder("/" + file.getName()).withMode(WriteMode.ADD).uploadAndFinish(is);
                    Log.i("Financier", "Dropbox: The uploaded file's rev is: " + fileMetadata.getRev());
                    return fileMetadata;
                } finally {
                    IOUtil.closeInput(is);
                }
            } catch (Exception e) {
                Log.e("Financier", "Dropbox: Something wrong", e);
                throw new ImportExportException(R.string.dropbox_error, e);
            }
        } else {
            throw new ImportExportException(R.string.dropbox_auth_error);
        }
    }

    List<String> listFiles() throws Exception {
        if (authSession()) {
            try {
                List<String> files = new ArrayList<String>();
                ListFolderResult listFolderResult = dropboxClient.files().listFolder("");
                for (Metadata metadata : listFolderResult.getEntries()) {
                    String name = metadata.getName();
                    if (name.endsWith(".backup")) {
                        files.add(name);
                    }
                }
                Collections.sort(files, new Comparator<String>() {
                    @Override
                    public int compare(String s1, String s2) {
                        return s2.compareTo(s1);
                    }
                });
                return files;
            } catch (Exception e) {
                Log.e("Financier", "Dropbox: Something wrong", e);
                throw new ImportExportException(R.string.dropbox_error, e);
            }
        } else {
            throw new ImportExportException(R.string.dropbox_auth_error);
        }
    }

    public InputStream getFileAsStream(String backupFile) throws Exception {
        if (authSession()) {
            try {
                return dropboxClient.files().downloadBuilder("/" + backupFile).start().getInputStream();
            } catch (Exception e) {
                Log.e("Financier", "Dropbox: Something wrong", e);
                throw new ImportExportException(R.string.dropbox_error, e);
            }
        } else {
            throw new ImportExportException(R.string.dropbox_auth_error);
        }
    }
}
