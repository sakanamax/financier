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
import static org.junit.Assert.fail;

// ==============================================================================
// Dropbox PKCE 認證與憑證分流單元測試
// ==============================================================================
// 目的：驗證 Dropbox.APP_KEY 非空契約、startOAuth2PKCE 啟動參數、completeAuth 狀態流轉與未授權錯誤回傳。
// 原因：確保升級 Dropbox SDK v5 後，PKCE 流程與新舊 Token 相容邏輯不會在後續重構時退化。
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
    public void completeAuth_storesRefreshToken_whenPkceReturnsRefreshToken() {
        // Arrange
        InMemoryTokenStore tokenStore = new InMemoryTokenStore(null);
        DbxCredential pkceCredential = new DbxCredential(
                "short-lived-access-token",
                1700000000L,
                "pkce-refresh-token-xyz",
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

        // Assert
        assertEquals("PKCE 授權完成後應優先儲存 refreshToken", "pkce-refresh-token-xyz", tokenStore.getToken());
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
        assertEquals("無 refreshToken 時應 fallback 儲存 accessToken", "legacy-only-access-token", tokenStore.getToken());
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
    public void buildCredentialFromToken_distinguishesShortRefreshTokenAndLongLegacyTokenBoundary() {
        // Arrange
        String shortRefreshToken = "refresh_token_under_50_chars";
        String longLegacyAccessToken = "legacy_access_token_0123456789012345678901234567890123456789";

        // Act
        DbxCredential pkceMode = Dropbox.buildCredentialFromToken(shortRefreshToken);
        DbxCredential legacyMode = Dropbox.buildCredentialFromToken(longLegacyAccessToken);

        // Assert
        assertEquals("短於 50 字元應放入 refreshToken 欄位", shortRefreshToken, pkceMode.getRefreshToken());
        assertEquals("PKCE 模式預設填入 dummy_token 觸發自動刷新", "dummy_token", pkceMode.getAccessToken());
        assertNull("50 字元以上舊版長效 Token 的 refreshToken 應為 null", legacyMode.getRefreshToken());
        assertEquals("50 字元以上舊版長效 Token 應直接作為 accessToken", longLegacyAccessToken, legacyMode.getAccessToken());
    }

    @Test
    public void uploadFile_throwsImportExportAuthError_whenNoTokenIsStored() throws Exception {
        // Arrange
        File backupFile = tempFolder.newFile("unauthenticated.backup");
        InMemoryTokenStore emptyStore = new InMemoryTokenStore(null);
        Dropbox dropbox = new Dropbox(
                new ContextWrapper(null),
                (ctx, appKey, config) -> {},
                () -> null,
                emptyStore,
                null
        );

        // Act & Assert
        try {
            dropbox.uploadFile(backupFile);
            fail("未授權狀態呼叫 uploadFile 應拋出 ImportExportException");
        } catch (ImportExportException expected) {
            assertEquals("錯誤資源 ID 應為 dropbox_auth_error", R.string.dropbox_auth_error, expected.errorResId);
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
