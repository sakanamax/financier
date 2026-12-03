package com.handydev.financier.export.dropbox;

import android.content.Context;
import android.content.ContextWrapper;

import com.dropbox.core.DbxRequestConfig;
import com.dropbox.core.oauth.DbxCredential;
import com.handydev.financier.R;
import com.handydev.financier.export.ImportExportException;

import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import java.io.File;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;
import static org.junit.Assert.fail;

// ==============================================================================
// Dropbox PKCE 認證與 DbxCredential JSON 序列化單元測試
// ==============================================================================
// 目的：驗證 Dropbox.APP_KEY 非空契約、startOAuth2PKCE 啟動參數、DbxCredential JSON 往返序列化（含 >=50 字元長 refreshToken）、舊版純文字 Token 相容與錯誤回傳。
// 原因：防止依賴字元長度猜測 Token 類型導致長 refreshToken 被誤判為無效 accessToken（Issue #25 補強）。
public class DropboxTest {

    @Rule
    public TemporaryFolder tempFolder = new TemporaryFolder();

    @Test
    public void appKey_isConfiguredAndNonBlank_forPkceAuthentication() {
        // Arrange
        String configuredKey = Dropbox.APP_KEY;

        // Act
        boolean isBlank = configuredKey == null || configuredKey.trim().isEmpty();

        // Assert
        assertNotNull("Dropbox APP_KEY 不可為 null", configuredKey);
        assertFalse("Dropbox APP_KEY 不可留空或僅含空白", isBlank);
    }

    @Test
    public void startAuth_invokesPkceStarterWithAppKeyAndClientIdentifier() {
        // Arrange
        Context fakeContext = new ContextWrapper(null);
        AtomicReference<String> capturedAppKey = new AtomicReference<>();
        AtomicReference<DbxRequestConfig> capturedConfig = new AtomicReference<>();
        InMemoryTokenStore tokenStore = new InMemoryTokenStore(null);

        Dropbox dropbox = new Dropbox(
                fakeContext,
                (ctx, appKey, requestConfig) -> {
                    capturedAppKey.set(appKey);
                    capturedConfig.set(requestConfig);
                },
                () -> null,
                tokenStore,
                null
        );

        // Act
        dropbox.startAuth();

        // Assert
        assertEquals("startAuth 必須將設定好的 APP_KEY 傳給 startOAuth2PKCE", Dropbox.APP_KEY, capturedAppKey.get());
        assertNotNull("startAuth 必須建立非空的 DbxRequestConfig", capturedConfig.get());
        assertEquals("Client identifier 應固定為 Financier", "Financier", capturedConfig.get().getClientIdentifier());
    }

    @Test
    public void completeAuth_serializesFullCredentialJsonAndRestoresLongRefreshToken_whenPkceSucceeds() {
        // Arrange
        InMemoryTokenStore tokenStore = new InMemoryTokenStore(null);
        String longRefreshToken = "M_0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
        assertTrue("測試用 refreshToken 應大於 50 字元以涵蓋先前閾值漏洞", longRefreshToken.length() > 50);

        DbxCredential pkceCredential = new DbxCredential(
                "sl.short-lived-access-token-abc",
                1700000000000L,
                longRefreshToken,
                Dropbox.APP_KEY
        );
        Dropbox dropbox = new Dropbox(
                new ContextWrapper(null),
                (ctx, appKey, config) -> {},
                () -> pkceCredential,
                tokenStore,
                null
        );

        // Act
        dropbox.startAuth();
        dropbox.completeAuth();
        String storedJson = tokenStore.getToken();
        DbxCredential restored = Dropbox.buildCredentialFromToken(storedJson);

        // Assert
        assertNotNull("PKCE 授權完成後必須寫入序列化憑證字串", storedJson);
        assertTrue("儲存內容應為 JSON 物件格式", storedJson.trim().startsWith("{"));
        assertNotNull("應能從 JSON 完整還原 DbxCredential", restored);
        assertEquals("超過 50 字元的長 refreshToken 必須完整保留於 refreshToken 欄位", longRefreshToken, restored.getRefreshToken());
        assertEquals("短期 accessToken 應一併保留避免每次重啟多打一次換票請求", "sl.short-lived-access-token-abc", restored.getAccessToken());
        assertEquals("過期時間戳應完整保留", Long.valueOf(1700000000000L), restored.getExpiresAt());
        assertEquals("APP_KEY 應完整保留以支援自動換票", Dropbox.APP_KEY, restored.getAppKey());
    }

    @Test
    public void completeAuth_fallsBackToAccessToken_whenRefreshTokenIsNullBoundary() {
        // Arrange
        InMemoryTokenStore tokenStore = new InMemoryTokenStore(null);
        DbxCredential accessOnlyCredential = new DbxCredential(
                "legacy-only-access-token",
                -1L,
                null,
                Dropbox.APP_KEY
        );
        Dropbox dropbox = new Dropbox(
                new ContextWrapper(null),
                (ctx, appKey, config) -> {},
                () -> accessOnlyCredential,
                tokenStore,
                null
        );

        // Act
        dropbox.startAuth();
        dropbox.completeAuth();

        // Assert
        assertEquals("無 refreshToken 時應 fallback 儲存純文字 accessToken", "legacy-only-access-token", tokenStore.getToken());
    }

    @Test
    public void completeAuth_doesNotOverwriteStoredToken_whenStartAuthWasNotCalledBoundary() {
        // Arrange
        InMemoryTokenStore tokenStore = new InMemoryTokenStore("existing-valid-token");
        AtomicInteger saveCount = new AtomicInteger(0);
        DbxCredential strayCredential = new DbxCredential(
                "stray-access",
                1700000000L,
                "stray-refresh",
                Dropbox.APP_KEY
        );
        Dropbox dropbox = new Dropbox(
                new ContextWrapper(null),
                (ctx, appKey, config) -> {},
                () -> strayCredential,
                new Dropbox.TokenStore() {
                    @Override
                    public String getToken() {
                        return tokenStore.getToken();
                    }

                    @Override
                    public void saveToken(String token) {
                        saveCount.incrementAndGet();
                        tokenStore.saveToken(token);
                    }

                    @Override
                    public void removeToken() {
                        tokenStore.removeToken();
                    }
                },
                null
        );

        // Act
        dropbox.completeAuth();

        // Assert
        assertEquals("未先呼叫 startAuth 時不應觸發 saveToken", 0, saveCount.get());
        assertEquals("既有 Token 應保持不變", "existing-valid-token", tokenStore.getToken());
    }

    @Test
    public void buildCredentialFromToken_wrapsLegacyPlainAccessTokenWithoutExpiration_whenStoredStringIsNotJson() {
        // Arrange
        String legacyLongLivedAccessToken = "legacy_access_token_0123456789012345678901234567890123456789";

        // Act
        DbxCredential legacyCredential = Dropbox.buildCredentialFromToken(legacyLongLivedAccessToken);

        // Assert
        assertNotNull("舊版純文字長效 Token 應成功建立憑證", legacyCredential);
        assertEquals("舊版純文字 Token 應直接作為 accessToken", legacyLongLivedAccessToken, legacyCredential.getAccessToken());
        assertNull("舊版純文字 Token 的 refreshToken 應為 null", legacyCredential.getRefreshToken());
        assertNull("舊版純文字長效 Token 不應帶有過期時間戳", legacyCredential.getExpiresAt());
    }

    @Test
    public void buildCredentialFromToken_returnsNull_whenStoredValueIsBlankOrCorruptedJsonBoundary() {
        // Arrange & Act
        DbxCredential fromNull = Dropbox.buildCredentialFromToken(null);
        DbxCredential fromBlank = Dropbox.buildCredentialFromToken("   ");
        DbxCredential fromCorruptedJson = Dropbox.buildCredentialFromToken("{corrupted-json");

        // Assert
        assertNull("null 輸入應回傳 null", fromNull);
        assertNull("空白字串輸入應回傳 null", fromBlank);
        assertNull("損毀之 JSON 字串應安全回傳 null 而非拋出未捕捉例外", fromCorruptedJson);
    }

    @Test
    public void uploadFile_throwsImportExportAuthError_whenNoTokenOrCorruptedJsonIsStored() throws Exception {
        // Arrange
        File backupFile = tempFolder.newFile("unauthenticated.backup");
        Dropbox unauthDropbox = new Dropbox(
                new ContextWrapper(null),
                (ctx, appKey, config) -> {},
                () -> null,
                new InMemoryTokenStore(null),
                null
        );
        Dropbox corruptedJsonDropbox = new Dropbox(
                new ContextWrapper(null),
                (ctx, appKey, config) -> {},
                () -> null,
                new InMemoryTokenStore("{broken-credential-json"),
                null
        );

        // Act & Assert
        try {
            unauthDropbox.uploadFile(backupFile);
            fail("未授權狀態呼叫 uploadFile 應拋出 ImportExportException");
        } catch (ImportExportException expected) {
            assertEquals("錯誤資源 ID 應為 dropbox_auth_error", R.string.dropbox_auth_error, expected.errorResId);
        }

        try {
            corruptedJsonDropbox.uploadFile(backupFile);
            fail("儲存損毀憑證 JSON 時呼叫 uploadFile 應拋出 ImportExportException 提示重新授權");
        } catch (ImportExportException expected) {
            assertEquals("損毀憑證 JSON 應轉為 dropbox_auth_error", R.string.dropbox_auth_error, expected.errorResId);
        }
    }

    private static class InMemoryTokenStore implements Dropbox.TokenStore {
        private String token;

        InMemoryTokenStore(String initialToken) {
            this.token = initialToken;
        }

        @Override
        public String getToken() {
            return token;
        }

        @Override
        public void saveToken(String token) {
            this.token = token;
        }

        @Override
        public void removeToken() {
            this.token = null;
        }
    }
}
