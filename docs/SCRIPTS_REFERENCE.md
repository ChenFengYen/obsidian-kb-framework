# Scripts 參考

v2 只保留診斷、圖譜與附件治理工具。所有工具預設提供資訊或執行明確計畫，不自動建立知識關係。

## 核心工具

| Script | 用途 | 寫入行為 |
|:--|:--|:--|
| `vault_health.py` | richness、孤兒、壞連結、MOC 覆蓋 | 報告寫入系統暫存目錄 |
| `note_graph.py` | hub、bridge、cluster、跨領域缺口 | 報告或 JSON |
| `audit_images.py` | 圖片引用與孤立附件稽核 | 只產生報告，寫入系統暫存目錄（`VAULT_AUDIT_REPORT_DIR` 可改） |
| `rename_images.py` | 依人工核准計畫重命名附件 | 會修改，先 dry-run |
| `config.py` | 共用 vault 路徑與模組設定 | 不寫入 |
| `moc_health.py` | `KB-STRUCT-002` 的檢查：同圖孤立筆記、MOC 不可達筆記、共用筆記卻互不相連的 MOC 組合、有收錄筆記卻不連出任何 MOC 的 MOC | 不寫入 |
| `check_interactive.py` | `KB-VISUAL-005` 的檢查：HTML 動態呈現檔的位置、引用、嵌入尺寸、外部資源、編碼、沙箱內會失效的 API、本機啟用狀態；`--render` 在與外掛相同的沙箱 iframe 裡用 headless Chrome 截兩種寬度的圖 | 不寫入；截圖寫入系統暫存目錄 |

## 常用命令

```bash
python tools/vault_health.py --summary
python tools/vault_health.py --broken-links
python tools/vault_health.py --orphans
python tools/note_graph.py
python tools/audit_images.py
python tools/moc_health.py
```

## MOC 結構檢查

```bash
python tools/moc_health.py
python tools/moc_health.py --home Home.md --list-unreachable
```

輸出四項數字，對應 `KB-STRUCT-002` 的第 2、5、3 條與第 1、3 條。數字是線索不是判決：它指出該讀哪一張圖、哪一個交會點，關係句寫得好不好仍要人讀。MOC 的判定是檔名以 `_MOC.md` 結尾或位在 `Map/` 資料夾；首頁預設 `Home.md`，只當可達性的起點，不列入第 3、4 項。wikilink 依檔名與 frontmatter `aliases` 解析，不計 frontmatter（含 `up:`）、程式碼區塊與 `![[...]]` 嵌入。

## 動態呈現檔檢查

```bash
python tools/check_interactive.py
python tools/check_interactive.py --render Domain/Interactive/Note_topic.html
python tools/check_interactive.py --render Domain/Interactive/Note_topic.html --hash "#step=8"
```

預設模式有錯誤時結束碼為 1，只有提醒時為 0。嵌入語法的解析規則移植自 HTML Frame 外掛（MIT，出處與授權聲明見腳本檔頭），外掛改了解析規則時這裡要跟著改。`--render` 需要本機有 Chrome 或 Edge，找不到時以 `CHROME_PATH` 指定；它只產截圖，版面對不對由人看。截圖直接開頁面檔、在約 700 與 1600 px 各截一張，每個 `--hash` 再多截一組（逐步解說型頁面用它截「走到最後一步」的狀態，見 `KB-VISUAL-006`）；主控台訊息則在與外掛相同的沙箱 iframe 裡收。兩者分開，是因為沙箱 iframe 裡的計時器在 headless 截圖前不會觸發，靠計時器到達的狀態會停在初始畫面。相對路徑先找目前目錄，再相對 vault 根目錄。外掛的審查紀錄與安裝方式見 `SETUP.md`〈Optional: interactive pages〉。

## 可選論文工具

啟用 `paper_pipeline` 時，setup 會安裝：

- `extract_figures.py`
- `insert_figures.py`
- `status_tracker.py`

這些工具只處理 PDF、圖片與狀態，不注入概念連結。

## 已移除的 v1 工具

`concept_index.py`、`inject_links.py`、`extract_candidates.py`、`create_stubs.py`、`prepare_enrich_tasks.py` 與 QuickAdd stub macro 已移除。原因及升級方式見 `MIGRATION_V2.md`。

## Radial MOC overview

From the generated vault root, create a JSON file with `{}` for a structure-only map, or add reviewed decisions as below. Notes live under the domain's `Note/` folder and the MOC under `Map/`. Section headings use `## §1 Short name: explanation`. Use ` —— ` between listed notes and their relationship sentence. The page reads nested group names directly from the MOC.

```bash
python tools/moc_overview.py Example_MOC --curation decisions.json --preview
python tools/moc_overview.py Example_MOC --curation decisions.json --embed
python tools/moc_overview.py Example_MOC
python tools/check_interactive.py
```

The first build writes `Example/Interactive/Example_MOC_overview.html`. Subsequent builds read its stored curation. The embed is inserted once after frontmatter. Preview writes to the system temporary directory. With script execution disabled, the page still lists its notes. Re-enable a changed page in HTML Frame on each device.

Optional curation fields (omit any that do not apply):

- `relations`: objects with `a`, `b`, `dir` (`->` or `--`), `source` (`co` for the same line, `agent` for a contextual reading), and the exact `quote`.
- `layout`: for example `{"stages":[["§1"],["§2","§3"]],"meta":["§4"],"quote":"…"}`. Supply the exact source sentence supporting these annotations. Each section is used at most once. A band spans adjacent sections.
- `hubs`: objects with `note` and `quote`. `representatives`: objects with `label`, `rep`, `basis`, and an optional `quote`. For an explicitly named representative of an unlabeled list use `unlabeled_groups` with `line_quote`, `rep`, and `basis`.

Use `--all` to rebuild existing pages after template changes. The static checker reports a stale overview when the MOC content changes.
