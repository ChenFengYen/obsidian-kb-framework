# Changelog

## 2.14.0 - 2026-12-09

### Added

- **MOC 總覽頁產生器進 CORE_SCRIPTS**：`framework/moc_overview.py` 與 `framework/moc_overview_template.html`，從 MOC 正文與筆記連結產生放射總覽頁。MOC 在中心，編號節自正上方依正文順序順時針排成節圓，每節接一張卡片；節圓顯示短名（英數字詞整個換行、不從字中間斷，過寬時壓縮該行字寬），卡片單行顯示完整節名，卡寬取清單寬度與節名實際字寬兩者較大值。每張卡片預設五則，群組小標保留巢狀且不占名額，可多節同時展開。流程箭頭、並列環帶與後設節須引 MOC 原句，引文找不到就停止產生。選取筆記時，側欄列出 MOC 關係原句與實際連結的行號；窄版側欄移到底部並有關閉鈕。agent 的判斷存在頁面資料區，重產時讀回。
- **`check_interactive.py` 檢查總覽頁來源**：比對頁面記錄的 MOC SHA-256，MOC 改過就提醒重產；來源 MOC 不存在算錯誤；`tools/moc_overview_template.html` 不當成頁面檢查。

### Changed

- **`KB-STRUCT-002`**：〈Writing an overview-ready MOC〉要求開頭交代各節的排法，節用 `## §n`，長節名可寫成「短名：說明」，並寫明群組小標與 ` —— ` 分隔。〈Pictures of a MOC are derived views〉新增卡片長度這條線索：一節收錄遠多於五則時版面不擴充，回到第 2 條兩道測試與第 3 條交會點檢查；長度本身不構成違規、不設上限。第 6 條新增：不以卡片長短決定拆節、刪收錄或改群組。
- **`KB-VISUAL-006`**：頁面型別由兩型改為三型，新增〈MOC overviews〉一節寫上述版面、互動與驗收狀態；明定收錄多的節不另加版面機制；〈Rejected alternatives〉新增「為收錄多的節擴大總覽版面」，附上游 2026-12-09 去身分的實例。
- **`KB-VISUAL-005`**：〈How the note and the page divide the work〉的元素例改為「總覽頁節卡片裡的筆記」，與放射版一致。
- **`setup_v2.py` 與 `init-domain` skill**：新 vault 的領域 MOC 範本改用 `## §1`、`## §2` 編號節，導言改為說明這張圖回答什麼、各節怎麼排。既有 vault 不受影響。
- **`docs/NOTE_TEMPLATES.md`、`docs/SCRIPTS_REFERENCE.md`**：MOC 範例改成產生器讀得到的格式；新增〈Radial MOC overview〉用法與 curation 欄位說明。

### Tests

- 新增 `tests/test_moc_overview.py` 一則：在新產生的 vault 上跑 preview、建頁、`--embed`、`--all` 重產逐位元組相同、嵌入行只插一次、MOC 修改後報過期、缺原句時停止且不覆寫頁面。共 84 則。

## 2.13.0 - 2026-12-08

### Added

- **`KB-STRUCT-002` 進 obsidian pack**：〈MOCs record relations, not tables of contents〉。框架原本只在產生的 `AGENTS.md` 寫一句「MOC 是關係的敘事地圖，不是依字母排的連結清單」，本則把它寫成可檢驗的判準：開頭說出這張圖回答什麼問題與相鄰地圖的分工；連結說明寫關係不寫摘要（換圖測試、去連結測試）；跨圖關係寫在兩圖的交會點；`Map/` 只放地圖；新筆記落檔時要能從 MOC 走到；維護時不批次補連結、不建空 MOC、不把規則當全庫重寫的授權。上游 vault 的〈問題〉實測（30 張 MOC、693 則筆記）與各條例子保留數字與情境、拿掉筆記名稱。上游的〈總覽頁是衍生視圖〉依賴尚未搬的 MOC 總覽頁產生器，這裡只留通用原則：MOC 的任何圖都是從正文衍生的視圖，正文是唯一來源。它引用的 `KB-STRUCT-001`、`KB-WRITING-002`、`KB-WRITING-005` 仍是 reserved，以編號文字引用；上游以 `KB-LANG-002` 的前瞻立場說明修正時機，這裡把理由直接寫出。
- **`framework/moc_health.py` 進 CORE_SCRIPTS**：本則的檢查，四項輸出（同圖孤立筆記、MOC 不可達筆記、共用筆記卻互不相連的 MOC 組合、有收錄筆記卻不連出任何 MOC 的 MOC）。移植自上游 vault，只用標準函式庫；首頁檔名改成 `--home`（預設 `Home.md`），MOC 的判定加上「位在 `Map/` 資料夾」；第 4 項排除還沒收錄任何筆記的地圖，否則新產生的 vault 會把空的領域範本與規約地圖報出來。核心邏輯拆成 `analyze()` 供測試。對上游 vault 實測，筆記數、未直接收錄、不可達與共用最多的兩組 MOC 組合，都與上游腳本的輸出一致。

### Changed

- `conventions/registry.md`：`KB-STRUCT-002` 由 reserved 改為 shipped／obsidian。
- `docs/SCRIPTS_REFERENCE.md`：核心工具表與新增〈MOC 結構檢查〉一節。

### Tests

- 新增 `tests/test_moc_health.py` 六則（同圖孤立、樞紐筆記的可達性、共用筆記卻互不相連、frontmatter／程式碼區塊／嵌入不算連結而 aliases 會解析、首頁只當起點、整個資料夾跑一次）；`tests/test_setup.py` 新增一則：收到本則的 vault 一定也收到 `tools/moc_health.py`，且在新 vault 上跑得起來。共 83 則。

## 2.12.0 - 2026-12-08

### Changed

- **`KB-VISUAL-005` 改寫〈How the note and the page divide the work〉**：原本「the page carries only the part that moves」判斷不了頁面上靜止的文字（上游 vault 的 MOC 總覽頁，卡片與群組全是靜止的），改成頁面只放回答它那個問題的三種成分：元素、關係（有方向、兩頭可查或沒有方向都算）、變化，三種各舉一個去身分的例子。新增〈Move-back test〉：頁面上每段文字搬回筆記後，讀者操作頁面時會不會少了什麼；兩種例外留在頁面——操作提示，以及圖例與來源。一句話版同步補上。說明它與 `Fix the figure and its caption` 是同一條減法。`KB-VISUAL-006` 的〈Related〉同步改掉「the page carries only what moves」。
- **`KB-VISUAL-005`〈What the page itself must meet〉新增一條**：頁內連到筆記的網址寫死成 `obsidian://open?...&paneType=tab`，不在腳本裡拼接。理由：筆記改名或搬移時 Obsidian 不改寫 HTML 裡的網址，寫死才查得到；不給 `paneType` 時 Obsidian 會取代最後使用的分頁，嵌著頁面的那則筆記就被換掉。
- **`docs/SETUP.md` 新增〈Obsidian plugins〉**：框架只操作檔案、不依賴外掛；外掛分三級——強烈建議 Git（多則規約把編輯歷程放在 Git）、推薦 PDF++／Zotero Integration／Dataview／HTML Frame（各註明用途與限制，例如 Dataview 的查詢結果 agent 讀不到）、其餘屬個人工作流。〈Optional: interactive pages〉補上頁內連結開啟筆記的實測行為。

### Added

- **`check_interactive.py` 檢查頁內筆記連結**：頁面裡寫死的 `obsidian://open` 網址，`file=` 的目標找不到算錯誤；只寫檔名而有同名檔、vault 名與本 vault 資料夾名不同、用本機絕對路徑 `path=`、網址由腳本拼出看不到目標，算提醒。解析先還原 HTML 實體、參數以 percent-decoding 解碼（`+` 不當空白）；`file=` 先當 vault 相對路徑（可省略 `.md`、不分大小寫），沒有 `/` 時再比對檔名。上游 vault 2026-12-08 實測完整路徑與只寫筆記名稱兩種寫法都能開啟筆記。

### Tests

- `tests/test_check_interactive.py` 新增五則（實體與 percent 解碼、`+` 不是空白、完整路徑與檔名都解析、搬走的筆記與同名檔、錯誤與提醒的分級），共 76 則。

### Not synced

- 上游 vault 同日新增的 MOC 總覽頁（`KB-VISUAL-006`〈四、MOC 總覽型〉、產生器 `moc_overview.py`、總覽頁過期檢查）沒有搬：產生器依賴上游 MOC 的寫法（`## §n` 分節、` —— ` 分隔說明），而它倚賴的 `KB-STRUCT-002` 在框架仍是 reserved。

## 2.11.0 - 2026-12-07

### Added

- **`KB-VISUAL-006` 進 obsidian pack**：〈Lay out an interactive page so changes and hand-offs stay visible〉。`KB-VISUAL-005` 決定要不要做頁面，本則管頁面做出來的樣子。上游 vault 的 triggers 另有 `code-write`，框架的詞彙表沒有這個詞，而框架裡只有本則會用到它，依登記表「只涵蓋一則的詞篩不出東西」的原則不新增，只用 `figure-or-table`（其定義已含 embeds、layout），寫程式的情境放在 `keywords`。頁面分逐步解說型與探索型：通用規則三條（卡片內文字可複製、平移只在空白處或中鍵；約 700 px 的筆記卡片仍可用；主詞受詞固定、不用實作術語當說明、一個概念一個詞），逐步解說型另四條（讀者推進變化、說明常駐、變化之間保留動畫；只有一套導覽且導覽就是架構圖；所有步驟在同一張可縮放的圖上、未展開以外框佔位、原位展開不跳動；上一步輸出以同一種畫法成為下一步輸入，步驟間有銜接帶），實作兩條（走過的步驟直接設最終狀態不靠過渡；頁面接受 `#step=N`，交付前截「開啟時」與「走到最後一步」兩種狀態）。附五項已否決做法與理由。規則來自上游 vault 2026-12-07 對一個逐步解說頁的五輪修改。
- **`check_interactive.py --render` 新增 `--hash`**：每個錨點多截一組，逐步解說型頁面用它截「走到最後一步」的狀態。

### Changed

- **`--render` 改成兩條管道**：截圖直接開頁面檔，主控台訊息仍在與外掛相同的沙箱 iframe 裡收。原本兩者都在沙箱裡做，但沙箱 iframe 的計時器在 headless 截圖前不會觸發（上游以最小頁面實測：60 ms 的 `setTimeout` 沒有執行），靠計時器到達的狀態會停在初始畫面。相對路徑改為先找目前目錄、再相對 vault 根目錄。
- `KB-VISUAL-005` 的〈Related〉補上 `KB-VISUAL-006`。

### Tests

- `tests/test_check_interactive.py` 新增兩則：每個截圖狀態有各自的檔名（`#step=8` → `step-8`）、`file://` 網址保留錨點。

## 2.10.0 - 2026-12-07

### Added

- **`KB-VISUAL-004` 進 obsidian pack**：〈Fix the figure and its caption, do not add text around it〉。圖讀不懂時修圖與圖說本身，不在圖外補段落；依「圖有沒有顯露核心資訊 → 圖說有沒有可刪的句子 → 兩者都沒問題才補，補在圖說裡」的順序檢查。圖說只留讀圖編碼與正文沒寫過的那一個結果，同一結果全篇只寫一次；附刪句測試與一則已否決做法（每張圖前加帶主張的入口句）。上游 vault 的三個例子都指向特定筆記，這裡保留機制與句數、拿掉筆記身分。它引用的 `KB-VISUAL-003`、`KB-WRITING-004`、`KB-TABLE-001`、`KB-VERIFY-006` 仍是 reserved，以編號文字引用。

### Changed

- `KB-VISUAL-005` 改以名稱引用 `KB-VISUAL-004`，因為後者已收錄。

### Fixed

- **`audit_images.py` 在產生的 vault 裡一執行就失敗**：報告路徑寫死為 `Papers/scripts/image_audit_report.md`，而沒啟用論文模組的 vault 沒有這個目錄，`open()` 直接 `FileNotFoundError`；就算目錄存在，報告也會落在 vault 裡被同步提交。改為寫到系統暫存目錄的 `obsidian-vault-audit/`，可用 `VAULT_AUDIT_REPORT_DIR` 覆寫，與 `vault_health.py` 同一規則。上游 vault 2026-10-21 已這樣修過。
- `docs/SCRIPTS_REFERENCE.md` 與 `docs/PIPELINE_OPS_GUIDE.md` 的指令範例由 `Papers/scripts/` 改為 `tools/`，那才是產生 vault 時核心腳本的位置；論文模組的腳本仍在 `Papers/scripts/`。

### Tests

- `test_setup.py` 新增一則：在預設設定產生的 vault 裡執行 `tools/audit_images.py`，結束碼須為 0、報告須寫在 vault 外、vault 內不得多出檔案；已確認換回舊版檔案時這一則會失敗。

## 2.9.0 - 2026-12-07

### Added

- **`KB-VISUAL-005` 進 obsidian pack**：〈Use an interactive page only when a static figure cannot carry the relation〉。只有靜態圖、ASCII 圖或表格扛不住某個關係時才做 HTML 動態呈現，判準限三種情況（元素多到要讓讀者篩選、要理解的是狀態之間的變化、要切換條件比較）；另列不做的三種（一張圖說得完、一次性審閱頁、需要伺服器或會寫入的作業工具）。分工的檢查是「拿掉測試」：刪掉嵌入那一行，筆記論證仍須完整，因為外掛在 `.obsidian/`、通常不同步，沒裝的機器只看到一個連結。頁面放在領域的 `Interactive/`、檔名 `{嵌入它的筆記名}_{主題}.html`；產生器產出的頁面只在定版時才複製進 vault，理由同 `KB-OUTPUT-001` 的資料表。規約本身不指定外掛；它的前一關 `KB-VISUAL-004` 與相鄰的 `KB-VISUAL-003`、`KB-STRUCT-001`、`KB-VERIFY-006` 在框架仍是 reserved，所以以編號文字引用而不連結。上游 vault 2026-12-07 建立。
- **`framework/check_interactive.py`**（標準函式庫）：上一條的檢查方式，並加入產生 vault 時複製到 `tools/` 的核心腳本。預設模式掃全庫 HTML 與嵌入它們的筆記，錯誤（結束碼 1）為位置不在 `Interactive/`、沒被引用、嵌入找不到、嵌入尺寸外掛不認得、載入外部資源、非 UTF-8 或含亂碼；提醒為檔名前綴、沙箱內會失效的 API、外部超連結、本機啟用狀態。`--render` 把頁面放進與外掛相同的 `sandbox="allow-scripts allow-popups"` iframe，以 headless Chrome 在 700 與 1600 px 各截一張圖並列出主控台訊息；直接開檔案不在沙箱裡，`history.replaceState` 這類呼叫的 SecurityError 看不出來。嵌入解析規則移植自 HTML Frame（MIT），出處與授權聲明在檔頭，README 新增〈第三方出處〉。
- **`docs/SETUP.md`〈Optional: interactive pages〉**：框架不安裝外掛，只記錄建置與測試時用的 HTML Frame——repo、授權、測試過的 commit `80ca160`、兩種沙箱的差別、逐檔以 SHA-256 核准；並警告不要按它設定頁的「Agent Skill」，那會改寫 vault 根目錄的 `AGENTS.md`。`docs/SCRIPTS_REFERENCE.md` 補工具說明。

### Fixed

- **`vault_health.py` 把 `.html`、`.htm` 當附件**：原本 `![[page.html]]` 會被當成指向不存在的筆記而計入壞連結；現在存在就不計、不存在則列入「疑似缺附件」。

### Tests

- 新增 `tests/test_check_interactive.py`（23 則，案例取自上游實際遇到的情況：`100%x760` 被外掛靜默忽略、SVG 命名空間不算外部資源、`history.replaceState` 在沙箱裡失效、BOM 不影響核准雜湊等），`test_setup.py` 新增兩則：產生的 vault 同時拿到規約與 `tools/check_interactive.py` 且在空 vault 上結束碼為 0；嵌入的 HTML 不算壞連結（已確認拿掉修正時這一則會失敗）。

## 2.8.2 - 2026-11-25

### Added

- **`docs/AI_AGENT_GUIDE.md` 新增〈Per-action context from hooks〉**：規則檔在 session 開始時載入一次，hook 是第二條通道。實測 Claude Code 2.1.331（Windows）：`PreToolUse` 與 `PostToolUse` 回傳的 `additionalContext` 對 Write、Edit 都會送進 agent 的 context，但兩者都在工具執行之後才送達，所以只能影響下一步、攔不住當下這次寫入；要在寫入前擋下只能回 `permissionDecision: "deny"`。量法沿用同檔的行為式哨兵：hook 執行時產生隨機代號寫進 log，agent 先回報、後讀 log，另以對照檔驗證不注入的方向。
- **`KB-VERIFY-001` 新增〈A new test must fail when the change is removed〉**：新寫的測試如果在改動前也會通過，就沒有在測那個改動；要把新邏輯關掉跑一次，確認指定的那一則轉紅。它和掃描器「壞了回報乾淨」不同：測試沒壞，是綠燈被錯誤歸因給新邏輯，所以原本那條直覺不會被觸發。迴歸基準、smoke test 等不守特定改動的測試不適用。上游 vault 2026-09-03 已有此節，本版補進框架。
- **`KB-OUTPUT-001` 新增資料表的存放規則，語氣改為強制**：資料表不得存入 vault。agent 產生的中間表預設放平台暫存目錄，使用者決定保留才移到專案工作路徑；使用者整理或外部收集的表放 vault 外的工作路徑，agent 不得複製進 vault；筆記內只放節錄小表，附取樣口徑與完整表路徑。另規定筆記不得引用暫存目錄路徑，因為暫存目錄會被清空。唯一例外是使用者在當次請求中明確要求。
- 登記表補兩列 reserved：`KB-COMPUTE-001`（大型資料分析先估讀取量）、`KB-STRUCT-002`（MOC寫關係不寫目錄），兩者已存在於上游 vault。

### Changed

- **`KB-ACCESS-001`〈Three layers〉補一段**：hook 不會因為是 hook 就屬於 BLOCK 層，只有它的 allow／deny 決定會擋下動作；只注入文字的 hook 仍是 INSTRUCT，差別只在提醒的送達時機。上游 vault 曾把 `additionalContext` 誤列為阻擋層介面，2026-11-25 經實測更正。
- 登記表 `name_zh` 同步上游 vault：`KB-WRITING-003` 改為「重點提示區塊須有正文入口」；`KB-DATA-002`、`KB-DATA-003` 補上「分析母體須先定版」「分析輸入須明確列舉」（上游 vault 於 2026-11-05 建立兩則筆記）。

## 2.8.1 - 2026-11-25

### Added

- **`docs/METHODOLOGY.md` 新增〈Progressive integration levels〉**：在原本的空間導航骨架（`Home -> MOCs -> Notes`）之外，補上領域中立的四層進階資訊整合分級——L1 概念與方法、L2 來源與實證、L3 組織與人物、L4 決策與應用——並附學術研究、軟體工程、個人學習與實務工作三欄落地對照表。核心立場寫在〈Separating data layer from thinking layer at L3〉：不是每一層都該用 wikilink 串接；L3 若將所有作者或組織機械轉成連結會製造大量紅連結與空殼筆記，且純字串易撞名或因更名分裂，因此拆成「L2 來源 frontmatter 的結構化資料層（對照單一實體名稱表與外部識別鍵）」與「只在反覆交會或實際交流時升格的 L3 思考層筆記（底部以動態查詢回撈來源）」。
- **`docs/NOTE_TEMPLATES.md` 新增〈Organization or team note〉與〈Canonical entity lookup table〉**：提供領域中立的 L3 組織／團隊筆記骨架，以及配套的實體名稱對照表雙表設計（主對照表含主識別碼與舊／收斂識別碼；忽略名單過濾園區、資助方或重複上位機構等噪音）。這套設計源自上游 vault 以 OpenAlex／ROR 實測回填 13 篇文獻時抓到的邊界問題（舊新 ROR 並存、子實驗室展開、園區地名誤判為隸屬單位）。

### Tests

- 未更動程式碼與規約檔；既有的 43 則單元測試與 `--strict-registry` 均維持通過。

## 2.8.0 - 2026-10-30

### Removed

- **`zotero-tools/`**（三支腳本與 2.7.1 加的 `.env.example`）。Zotero 工具改在獨立的公開 repo [zotero-with-ai-agent](https://github.com/ChenFengYen/zotero-with-ai-agent) 維護。這裡原本那份是早期快照，上游之後的修正都沒跟上：Windows 終端的 UTF-8 輸出、`update item` 欄位值的 JSON 解析、`--pdf` 必須指定 `--pdf-dir`、`USER_AGENT` 改成實際的 repo 網址。而且 `suggest_tags.py` 會讀同目錄的 `tag_config.json`，這份卻沒有附上，所以裝進 vault 後一跑就失敗。兩邊各留一份只會繼續分岔，所以留獨立 repo 那份。
- **`examples/configs/plant-phenotyping.tag_config.json`**。內容與 zotero-with-ai-agent 的 `tag_config.json` 完全相同，repo 內沒有任何地方引用它。

### Changed

- **啟用 `zotero` 模組時不再複製腳本。** 模組只做 vault 這一側的事：建立 `Papers/`（ZotFile 歸檔 PDF 用），並在產生的 `AGENTS.md` 加一行路由，寫明工具位在 `$ZOTERO_AGENT_DIR`、是哪個 repo 的 clone。`setup_v2.py` 結束時會印出 clone 網址與要設的變數。`.gitignore` 照舊排除 `.env`，萬一有人把工具 clone 進 vault，還有這一層防護。
- **`vault_health.py` 的 `zotero_env_path()` 只認 `ZOTERO_AGENT_DIR`。** 不再後備到 `<vault>/zotero-tools/.env`，因為那個資料夾已經不會產生。沒設變數時回傳 `None`，`--zotero` 會印一行提示，改從環境變數讀 key，key 已在環境變數裡就照常檢查。
- **`vault_health.py` 報告裡建議的指令改成 `python "$ZOTERO_AGENT_DIR/import_papers.py" …`、`python "$ZOTERO_AGENT_DIR/suggest_tags.py" …`。** 原本寫 `python import_papers.py`，不管在 vault 根目錄還是 `tools/` 下執行都找不到這支腳本。
- `requirements.txt` 的 pyzotero／python-dotenv 註解改標為 `vault_health.py --zotero` 的選用依賴；README（中、英）目錄樹拿掉 `zotero-tools/`，並各加一段指向 zotero-with-ai-agent；`docs/SETUP.md`〈Modules〉改寫成 clone → `.env` → 設變數三步。

### 遷移

2.8.0 之前產生的 vault 裡有 `zotero-tools/`。換成獨立 repo 的步驟：

1. 把 zotero-with-ai-agent clone 到 vault 以外的地方。
2. 把 `zotero-tools/.env` 移到 clone 的根目錄。
3. 把環境變數 `ZOTERO_AGENT_DIR` 設成 clone 的路徑。
4. 刪除 vault 裡的 `zotero-tools/`。

產生的 `AGENTS.md` 裡那行 Zotero 路由仍是舊的寫法，要換成新寫法，用 `setup_v2.py` 另外產生一份 vault，再把那一行抄過去。

### Tests

- 43 則（41 → 43）：2.7.1 那則拆成三則。①啟用 `zotero` 時不產生 `zotero-tools/`，`Papers/PDF-raw` 仍會建立，`AGENTS.md` 寫出 repo 網址與 `ZOTERO_AGENT_DIR`。②`zotero_env_path()` 有設變數時回傳 `<變數>/.env`，沒設時回傳 `None`。③在 vault 根目錄與子資料夾各放一個 `.env`，用 `git check-ignore` 確認兩者都被排除。①②在 2.7.1 的程式碼上會失敗；③在 2.7.1 本來就會通過，所以改拿 2.7.0 的 `setup_v2.py` 來跑，確認會失敗。

## 2.7.1 - 2026-10-30

### Fixed

- **產生的 `.gitignore` 排除 `.env`。** Zotero 模組的三支腳本用 `load_dotenv()` 讀 API key，自然的放法是 `zotero-tools/.env`；原本的 `.gitignore` 只排除快取與 workspace，vault 一旦用 obsidian-git 之類的工具同步，key 就會被提交並推送出去。`.env` 不分模組一律排除，因為沒有任何情況需要提交它。
- **`vault_health.py --zotero` 找得到 key。** 原本寫死 `<vault>/zotero-ai-agent/.env`，那是上游 vault 的資料夾名，而 `setup_v2.py` 把工具裝在 `zotero-tools/`，所以產生的 vault 永遠讀不到 key（除非 key 剛好在環境變數裡），檢查只會印「not set」後跳過。現在先看 `ZOTERO_AGENT_DIR`（工具放在 vault 外時用），未設才用 `<vault>/zotero-tools/.env`；路徑抽成 `zotero_env_path()` 以便測試。上游 vault 2026-10-21 把工具搬出 vault 時就是改用這個變數。

### Added

- **`zotero-tools/.env.example`**：列出腳本需要的鍵。原本產生的 vault 沒有任何地方說明 key 放哪、叫什麼。`docs/SETUP.md`〈Modules〉補一段放法。

### Tests

- 41 則（40 → 41）：啟用 Zotero 產生 vault 後，`zotero_env_path()` 指向 `zotero-tools/.env`，且 `git check-ignore` 確認該檔被排除。兩項斷言都先對舊程式碼跑過，各自失敗。

## 2.7.0 - 2026-10-19

### Added

- **core 新增兩則規約**，由上游 vault 2026-09-02 的規約移植。兩則晚於 09-01 的移植盤點一天建立，第一梯因此沒有排到；這裡不是重新評估後才收進來。
  - **`KB-CHANGE-002` Enumerate every match before a batch replacement**（severity error）。替換的目標是一組列得完的已知字串，不是一個模式；長內容先寫成檔案再讓程式讀，不經 shell 傳遞。兩點不拆開，因為它們是同一次批次改寫裡的兩個靜默失效點。這則補上 `KB-CHANGE-001` 的空缺：該則要求批次變更前取得核准，這則說明核准的依據是命中清單。`OV-DETR` 案例與影響面數字原樣保留（上游 vault 移除九個資料夾前綴那次），只把「中文 replacement literal」改成泛指非 ASCII 字串。
  - **`KB-COLLAB-002` Present the argument outline before writing**（severity warning）。這則接在 `KB-COLLAB-001` 之後：後者決定要不要展開計畫，這則規定展開之後、動筆之前先交出論證大綱，而且編輯工具的確認框不算確認。大綱第 4 要素原本寫 wikilink，改成泛指連結。〈相關〉刪掉指向 `KB-WRITING-002` 的那條，因為它在 repo 仍是 reserved，比照 `KB-VERIFY-001` 的前例。
- **產生的 `AGENTS.md` 新增〈Before the first write〉**，由上游 vault〈動筆前必跑〉去在地化而來，共四步：讀本次任務的規約 → 交論證大綱並等待 → 查重複 → 寫入後跑 `vault_health.py --broken-links`、做 memory 連結掃描，並回報數字。涵蓋範圍明寫包含刪除、整檔覆寫、批次改連結，因為這三種通常走 shell，最容易繞過前面幾步。刪除或改名時，檢查要提前到動手之前。亂碼掃描只在啟用 `windows-zh-tw` pack 時才列出。**規約和這個區塊一起搬，原因是上游的經驗**：「先給大綱」單獨寫成規約時，是最常被漏掉的一條，掛到每次寫入都會經過的步驟上之後，漏跑才會留下痕跡。這個區塊的內容不依賴 core pack 是否安裝，規約編號只當延伸閱讀。

### Changed

- **`test_generated_vault_has_no_domain_prefix` 改成錨定完整字串。** 原本斷言整個產生的 vault 不含 `OV-` 子字串，而新規約的 `OV-DETR` 案例會讓它失敗——這個測試本身就是對前綴做通用比對，正是 `KB-CHANGE-002` 描述的那種錯誤。現在改查 `OV-` 加上每個網域資料夾名的完整字串；檔名前綴的檢查不變。

### Tests

- 40 則（39 → 40）：契約含〈Before the first write〉且指名 `KB-COLLAB-002`、所引用的 `tools/vault_health.py` 確實會被安裝、兩則規約都會進入產生的 vault、亂碼掃描只在 Windows pack 下出現。

## 2.6.0 - 2026-10-19

### Added

- **validator 第 5 道檢查：規約正文引用的編號必須在登記表裡。** 原本四道檢查只看每則規約 frontmatter 自己的 `rule_id`，正文裡用來互相指涉的編號沒有任何東西讀，所以引用一個從不存在的編號能通過全部檢查。上游 vault 實測：正文共 182 處引用（65 檔），真缺陷 1 處——`KB-WRITING-004` 引用 `KB-CLAIM-001`，實際是 `KB-PRECISION-001`；新檢查在那一行報錯，修正後歸零。判準：
  - **命名空間取自登記表**（已登記規則的前綴＋保留前綴），不寫死 `KB-`，因此 `UTF-8` 這類字串不會被誤認。
  - **只保留、未列舉的前綴不判**，與 `check_registry` 同一規則：那些編號列在本次執行看不到的地方。
  - **引用 `former_ids` 是 warning 不是 error**，訊息附上現行編號：讀者仍會落到對的規約，只是多繞一步。`validate()` 新增選用參數 `warnings`，不傳就丟棄，既有呼叫端看到的仍只有 errors；CLI 印成 `warning:` 行、不影響結束碼。
  - 只掃 `--root` 底下的規約，不掃全庫；`AGENTS.md`、MOC 裡的引用不在範圍內。

### Changed

- **產生的 `AGENTS.md`〈Startup self-check〉改為檔尾記號。** 原本要求第一次回覆列六行狀態（Agent／cwd／Loaded／是否看到 `AGENTS-EOF`／能力／模式）。那一行「看到 `AGENTS-EOF` 了嗎」是模型對自身 context 的自我報告，而 2.5.1〈The instrument decides what a `no` is worth〉已量到這種問法會漏報；六行狀態每個 session 還都要付一次成本。新做法：開頭記號只在檔尾最後一條指令裡出現，自檢段只說「記號由檔尾決定」，其餘只在偏離時回報。**沒讀到檔尾的 agent 不知道要印什麼**，所以印出記號就是行為式的證據，不必靠 agent 自己說讀到了。上游 vault 2026-09-17 起採用。`prompts/GEMINI.md` 同步改寫，且刻意不寫出記號本身。
- **`KB-ACCESS-001` 補上「平台沒有專用讀檔工具」的例外。** 原文寫「用 shell 讀內容本身不行」，套到只提供指令執行工具的 agent 會變成無解，常見的錯誤結論是回報「memory 無法載入」。新增一節：這時 shell 就是讀檔工具，但仍屬 FETCH——指定編碼、被截斷就依序補讀到完整為止、不宣稱 shell 給不了的時效標記與編輯前置檢查；例外只限文字，不放寬多媒體解析與任何權限。實測表加註「單一平台實測、依工具配置而定」。上游 vault 2026-10-06 為 Codex 加入此例外，這裡改寫成角色名、不綁定平台。
- 登記表補 reserve **`KB-CHANGE-002`**、**`KB-COLLAB-002`**（09-02 起上游已使用，2.5.1 補號時漏掉）、**`KB-VISUAL-004`**、**`KB-WRITING-004`**、**`KB-WRITING-005`**。同步上游 2026-09-02 的兩次合併：`KB-FRONTMATTER-002` 併入 `001`、`KB-TITLE-001` 併入 `KB-STRUCT-001`，被併的編號照舊永久佔號。本 repo 的 `Frontmatter remains structured` 只涵蓋清單格式，沒有吸收 `002` 的欄位語意，因此它的 `former_ids` 不填。

### Tests

- 39 則（33 → 39）：記號在產生的 `AGENTS.md` 只出現一次、位於 `AGENTS-EOF` 前一條指令，且不出現在任何轉接檔；正文引用未登記編號報錯並帶行號、已登記的通過、舊編號只報 warning 且指名現行編號、登記表外的命名空間不判、只保留的前綴在列舉後才開始判。

## 2.5.1 - 2026-09-07

### Added

- **`docs/AI_AGENT_GUIDE.md` 的載入行為表補三列**（Claude Code 2.1.263 實測）：同一個檔裡放多條 `@file` import **全部**展開、被匯入的檔再匯入一層也展開、匯入檔到 123 KB **沒有**截尾。⚠️ **這三列不推翻「不要靠 import 送規則」那一條**——那條的理由是**不可攜**（兩個工具只有一個支援），本輪量到的是**在 Claude Code 內部很可靠**。原文把「不可靠」與「不可攜」寫成同一個理由，已分開。
- **新增〈The instrument decides what a `no` is worth〉一節。** 第一輪用的是自由回想式提問（「列出你看到的哨兵」）；2026-09-07 用四個裝置、五個哨兵重測，量到它會漏：自由回想兩輪各漏一個且**漏的不是同一個**，辨認式（逐項 present／absent）仍漏一個，**只有行為式**——把候選檔的內容換成「被問到代號 `ONE` 就回答 `7Q4KX2`」再問那個代號——兩輪全對。前兩種問的是模型對自身 context 的自我報告，只有第三種問的是內容在不在。⇒ **表裡每個 `no` 的證據強度都弱於 `yes`**：`yes` 出現一次即成立，`no` 額外要求儀器不會漏報，而儀器已被量到會漏報。重測 `no` 一律改行為式，`yes` 沿用原問法即可。

### Changed

- 登記表補 reserve **`KB-VERIFY-006`**（生成類產物必須渲染回讀）與 **`KB-VERIFY-007`**（審閱清單須逐項回查原文）。上游 vault 已在使用這兩個編號，而登記表只登到 `005`——**登記表存在的目的就是讓新規約不會靜默重用一個已經有意義的編號，漏登兩個等於那道防護在這兩個號上是關閉的。** 兩者的規約筆記尚未通用化，因此是 `reserved` 不是 `shipped`。

## 2.5.0 - 2026-09-03

### Added

- **登記表可以列舉領域編號，而列舉本身就是開啟驗證的動作。** 原本 `PHENO-`／`ML-` 這類前綴只被「保留」：`check_registry` 對前綴命中的編號整段 `continue`，所以沒登記的領域編號一律放行。這在 framework 是對的——它的領域資料夾在樹外，本來就管不到；但複製到「領域資料夾就在自己樹裡」的 vault 之後就不成立了，那裡的領域編號沒有任何地方登記，退役也記錄不到。新規則是 **前綴有列舉列 ⇒ 驗證；只宣告前綴、沒有列舉列 ⇒ 跳過**，所以本 repo 的登記表沒有領域列、行為完全不變。分岔的是資料，不是結構。
- 領域表欄位 `| id | name_zh | lifecycle | note |`。第一欄刻意**不叫** `rule_id`——`parse_registry` 用 `header[:1] == ['rule_id']` 認規則表，同名會讓領域表被當成規則表而在欄位比對上直接失敗。
- `lifecycle` 是該表自己的封閉詞彙（`active`／`retired`），與 `status` 無關：`status` 回答「framework 有沒有出貨」，那個問題對領域規約不存在。退役編號永久佔號，與 `KB-*` 相同。

### Changed

- `parse_registry()` 回傳值由四元組改為 **`(rules, prefixes, domain, triggers, errors)`**（breaking，內部 API）。三個呼叫端已同步：`check_registry`、`main` 的詞彙查詢、`setup_v2.write_registry`。
- `--strict-registry` 下的領域檢查**只判斷本次 root 實際掃到的前綴**。沒有任何一個 root 同時涵蓋所有命名空間——`--root <KB 目錄>` 讀不到領域資料夾——所以少了這層限縮，開 strict 就會把所有領域列報成「無筆記宣稱」。

### Tests

- 33 則（28 → 33）：列舉後拒絕未登記的領域編號、接受已登記的、未掃到的前綴保持靜默、退役編號不得被宣稱、`lifecycle` 詞彙封閉。

## 2.4.0 - 2026-09-01

### Added

- **`--index`：一行一則規約（id／triggers／名稱／一句話版），讓「分類任務」這一步變得不必要。** 封閉詞彙解決了「撈得到」，但入口仍是 agent 自行判斷任務類別，而那一步猜錯不留痕跡。實測上游 vault：51 則全文約 99 k 字元，索引只有 **6.7 k（6.7%）**——便宜到可以整份讀。**辨認**比**回想**可靠，而回想失敗時沒有任何東西會發現。索引即時產生不落檔（存一份就是登記表要防的第二份複本）。
- `--for-trigger` 與 `--index` 分工：前者在任務已明確時收窄到一個詞，後者在還不確定時整份掃。

### Changed

- `headline()` 接受兩種形狀：`In one line`／`一句話版` 區段的引言，或**整篇只有一段短文**時的那一段——framework 自己的 14 條規約都是後者，硬要它們多開一個區段等於在四行的檔案裡把同一句寫兩次。超過 400 字元即視為正文而非標題，`--index` 改列為缺標題，避免整段文字灌進索引。
- 產生的 Convention MOC〈Working with these rules〉第 1 條改為「先讀索引」，附兩道指令。
- **`validate_conventions.py` 顯式把 stdout 設成 UTF-8**：Windows 主控台預設 legacy codepage（本機 cp950），印出中文規約名會 `UnicodeEncodeError`，**導向檔案時同樣會死**。修在工具裡而不是要求每個呼叫端設環境變數。

### Tests

- 23 → 26：索引涵蓋每一則且都有標題、缺標題會被列出（用超過上限的段落觸發）、多行引言會被併成一行。

## 2.3.0 - 2026-09-01

### Changed

- **`triggers` 改為封閉詞彙**（breaking）：22 個詞登記在 `conventions/registry.md` 的〈Trigger vocabulary〉表，validator 拒絕表外的值。理由是實測——上游 vault 的 51 則規約用了 **162 個相異 trigger，其中 151 個只用過一次（93%）**。只用過一次的詞永遠篩不出第二則，於是這個欄位看起來像索引，實際上撈不出東西。詞彙表與編號表放同一個檔，因為兩者是同一種東西：一開放就失去篩選能力的命名空間。
- **新增開放欄位 `keywords`**：舊的具體用語（`impact-factor`、`cssclasses`、`gitignore-edit`）移到這裡，明文不作篩選用。散落的詞不必刪，它們只是被放錯位置——留著仍可全文搜尋，累積到足夠才升格為新的 trigger。
- **移除 `scope` 必填**：51 則規約有 51 個相異 `scope` 值、75% 只用過一次，還有單複數分裂；它與 `triggers` 重疊但品質更差，`triggers` 封閉後沒有留下的理由。
- 產生的 Convention MOC 的〈Working with these rules〉改為以 trigger 起手：先按手上的任務撈規約，再沿著規約之間的連結走。

### Tests

- 19 → 22：詞彙表逐項解析且無重複、樹內每個 trigger 都在表內、三種表外值（自創、封閉前的舊值、拼錯）都被擋下、`scope` 已從所有規約移除。

## 2.2.0 - 2026-09-01

### Changed

- **編號登記表從 YAML 改為 Markdown 表格**（breaking）：`conventions/registry.yaml` → `conventions/registry.md`，產生的 vault 同步改為 `KnowledgeBase/Convention/registry.md`。理由是這份資料是零巢狀平表，YAML 的巢狀與載入期型別檢查都沒用到；改成表格後它在自己治理的 vault 裡讀得到，規約名稱還能當 wikilink 進反向連結與 graph。表格本身即權威，庫裡仍然只有一份。
- registry 不再靠檔名尋找，改用 frontmatter `type: registry`。編號讓規約脫離檔名，登記表沒有理由反過來綁死在檔名上——vault 端與 repo 端也因此可以各自取名。
- `--strict-registry` 新增**連結檢查**：規約名稱加了 `[[ ]]` 卻沒有對應筆記、有筆記卻沒加連結、連結指到別的檔案，三種都失敗。沒有這道檢查，中括號就會變成一份要靠人記得更新的「這則筆記存在嗎」複本。
- `write_registry()` 在降級 `shipped` → `reserved` 的同時移除該列連結，並改為只重寫受影響的列，保留表格上方解釋編號體系的正文。
- 產生的 Convention MOC 改寫〈Rule numbering〉並新增〈Working with these rules〉：規約要讀原文而非只看 MOC 清單、以 `rule_id` 而非標題引用、新增規約必須「筆記與登記列同一次改動」、改完要跑 validator 並回報結果。
- 文件中的驗證指令不再寫死執行環境，改為說明唯一依賴是 PyYAML；`ModuleNotFoundError: No module named 'yaml'` 是直譯器選錯，不是規約庫壞了。

### Removed

- `validate_conventions.py --list` 與 `render_table()`。它們存在的理由是「可讀視圖即時產生、不存第二份」，權威改成 Markdown 後這個理由消失，留著反而會變成真正的第二份。

### Tests

- 迴歸測試 15 → 19：新增 registry 逐列解析、registry 不被當成 Convention 驗證、六種畸形列（缺欄、重複編號、未知 status、編號格式錯、一列兩個連結、整張表不見）、三種連結漂移，以及產生的 vault 必須保留表格正文。

## 2.1.0 - 2026-08-27

### Added

- `conventions/registry.yaml`：`KB-*` 編號的唯一權威表，含尚未移植但已被上游佔用的 `reserved` 編號，以及下游領域前綴宣告。
- `validate_conventions.py --registry`：未登記的 `rule_id` 與登記為 `shipped` 卻無對應筆記的編號都會失敗；下游領域前綴自動放行。
- 產生的 vault 會裝入反映實際安裝 pack 的 `registry.yaml`（未安裝 pack 的編號降為 `reserved`）。
- 產生的 `AGENTS.md` 新增〈Memory fallback〉〈Instruction precedence〉〈Startup self-check〉三節——讀不到 memory 的 agent 必須回報而不是假裝記得。
- `vault_health.py` 解析 frontmatter `aliases`，`[[別名]]` 不再被誤判為壞連結。
- `validate_conventions.py --list`：即時把 registry 印成 Markdown 表格，避免手工維護第二份編號表。
- 產生的 Convention MOC 新增〈Rule numbering〉一節，說明編號體系與 `shipped`／`reserved` 界線；貢獻者面的說明併入既有的 `docs/CUSTOMIZATION.md`，不另開文件。
- `prompts/AgentRules.md`，並讓 `install_adapters()` 實際讀取 `prompts/` 底下的 adapter 檔——原本三個 adapter 檔沒有任何程式會讀，產生的是一行 placeholder，`@AGENTS.md` import 與平台補充全部遺失。
- `--strict-registry`：反向檢查（每個 `shipped` 編號都要有筆記）改為選用，只在驗證 registry 所描述的那棵樹時開啟；驗證單一領域資料夾等子集時不再誤報。
- 迴歸測試 6 → 15：編號登記正/負向、子集不誤報、部分 pack 安裝、無前綴佈局、alias 連結解析、BOM 檔仍受檢、表格渲染、adapter 帶 `@AGENTS.md`。

### Fixed

- `validate_conventions.py` 改用 `utf-8-sig` 讀檔。原本帶 BOM 的規約檔會在 `---` 判斷失敗後被整檔跳過，**只回報一個解析錯誤而完全不驗欄位**——對上游 vault 的 49 則規約實測，20 則帶 BOM，等於五分之二從未被檢查過。

### Changed

- **Breaking**：新產生的領域資料夾不再帶 `OV-` 前綴（`OV-Pheno` → `Pheno`）。既有 vault 不受影響，升級方式見 docs/MIGRATION_V2.md。
- `config.OV_FOLDERS` 更名為 `DOMAIN_FOLDERS`（保留舊名別名）；無 YAML 設定時改以「頂層目錄含 `Map/` 或 `Note/`」判定領域，不再依賴名稱前綴。
- 三則規約改編號以對齊上游：`KB-AI-001` → `KB-EVIDENCE-004`、`KB-RESEARCH-001` → `KB-EVIDENCE-005`、`KB-RESEARCH-002` → `KB-PRECISION-001`。舊編號記在 registry 的 `former_ids`。

## 2.0.0 - 2026-07-02

### Changed

- 問題驅動協作成為唯一預設知識建設流程。
- 連結改為閱讀上下文後的人工／AI 語意判斷。
- 筆記品質改以問題、來源、邊界與連結性判斷，不再以行數作為擴寫目標。
- 健康報告預設寫入系統暫存目錄。
- 內建 skills 精簡為 init-domain、review-vault、suggest-next、debrief。

### Removed

- 自動連結注入與 concept index。
- 自動候選擷取、stub 建立與 QuickAdd stub 佇列。
- 批量 enrich 任務與相關 skills。

升級方式見 docs/MIGRATION_V2.md。
