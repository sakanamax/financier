package com.handydev.financier.db

import android.database.sqlite.SQLiteDatabase
import com.handydev.financier.model.Category

// ==============================================================================
// 分類記憶體快取（CategoriesCache）
// ==============================================================================
// 目的：快取目前 SQLiteDatabase 實例對應的分類清單，同時記錄資料庫實例雜湊以防跨資料庫（如測試切換或備份還原）讀取殘留舊資料。
object CategoriesCache {
    var categoriesList = ArrayList<Category>()
    private var cachedDbHash: Int = 0

    fun shouldRefresh(db: SQLiteDatabase?): Boolean {
        val currentHash = if (db != null) System.identityHashCode(db) else 0
        return categoriesList.isEmpty() || cachedDbHash != currentHash
    }

    fun updateCache(db: SQLiteDatabase?, categories: ArrayList<Category>) {
        cachedDbHash = if (db != null) System.identityHashCode(db) else 0
        categoriesList = categories
    }

    @JvmStatic
    fun clear() {
        cachedDbHash = 0
        categoriesList = ArrayList()
    }

    fun getCategory(id: Long): Category? {
        return categoriesList.firstOrNull { it.id == id }
    }
}
