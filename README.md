# 🏝️ EZ-RISK (`Take It Easy`)

> **In-Memory Commodity Risk Control & OpenXML Document Compiler**  
> 面向大宗商品贸易风控场景的纯内存流式 ETL、跨期风险核算与双端像素级公文自动化引擎

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.53.0-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Architecture](https://img.shields.io/badge/Sandbox-Zero--Disk%20BytesIO-2EA043)](#4-serverless-云原生生产架构)
[![OpenXML](https://img.shields.io/badge/OpenXML-MS%20Word%20%26%20WPS%20Locked-0078D4)](#3-核心工程突破-hardcore-engineering)

---

## 1. Why EZ-RISK?（问题定义与架构定位）

在大宗商品现货与基差贸易风控场景中，日常监控高度依赖从异构 ERP 导出的非标 Excel 台账，并最终交付**强格式规范的 Word 公文简报、复合表头汇总表及即时催收话术**。传统通用工具链在此场景存在明显断层：

- **BI 看板止步于可视化，无法编译公文**：Tableau / PowerBI 无法直接生成带动态红字预警、复合跨行合并表头、正文竖排与 15 列宽幅附表横排混排的 `.docx` 正式报告。
- **Power Query / VBA 难以承载非结构化语义与跨端分发**：面对人工填报的非结构化备注（如同一单元格混杂“实际逾期/曾逾期/部分回清日期”）、飘忽的表头偏移以及节假日导致的周度台账断档，公式维护成本极高；且本地宏文件存在敏感授信数据落盘外泄风险。

**EZ-RISK** 将整套风控作业抽象为一条**无状态、零落盘的内存编译流水线（In-Memory Risk Pipeline）**：

```text
Heterogeneous ERP Sheets (.xlsx/.xls)
   │
   ├─► [1. Adaptive Parser]    200-Row Sliding Header Scorer + Unicode Whitespace Sanitizer
   ├─► [2. Entity Resolver]    Dual-Dict Bracket Normalizer + GitHub REST Hot-Swappable Mapping
   ├─► [3. Domain Engines]     7 Vectorized Risk Pipelines (MTM Coverage / Upward Time-Series Backfill / Regex NLP)
   └─► [4. Artifact Compilers] OpenXML <w:tcW> Triple-Locked DOCX + Styled XLSX + Headless Formula/Grid PNG
```

---

## 2. 七大风控自动化流水线技术矩阵（7 Core Pipelines）

系统完整覆盖大宗贸易 **事前保证金准入 → 事中盯市追保与购销履约 → 事后授信限额与赊销账龄复盘** 全链路：

| Pipeline / 模块入口 | 输入拓扑与脏数据挑战 | 核心处理算子与领域规则实现 | 编译产物（`BytesIO` 零落盘流） |
| :--- | :--- | :--- | :--- |
| **📈 初始保证金流水线**<br>`utils/logic_init.py` | 双期 `WSBZJQKB` 原始表盲传；文件名日期格式异构（`YYYYMMDD` / `M.D` / 无年份），顶部含随机空行 | • **多正则时间距离分类器**：解析多格式文件名日期 + 特征词优先级决策树自动绑定 `T` 与 `T-1` 期<br>• **跨期状态转移追踪**：按合同号哈希继承历史原因分类；做集合差集（`Last_A_Overdue \ Today_All`）精准捕获**前一日已回清消失合同**<br>• **长账龄分层扫描**：向量化筛查 `B/E 类 ≥180d` 与 `C 类 ≥365d` 长期挂账明细，动态写入 `=SUBTOTAL(103,...)` 连续序号 | • 多 Sheet 条件染色台账（自动置顶 `A类逾期明细`）<br>• 分经营部群发催收文本<br>• 回款核销与长账龄预警卡片 |
| **📉 追加保证金流水线**<br>`utils/logic_add.py` | 30 行内表头漂移的追保填报表；总部全局与单大区汇报结构完全不同 | • **启发式表头打分器**：按核心字段命中数与非空密度双维排序定位真实表头，逐单元格克隆原表 `Font/Fill/Border`<br>• **组织层级自适应路由**：统计有效大区基数（剔除特定中心与空值），`N≥2 或 0` 自动编译总部多维汇总，`N=1` 自动下钻至单大区经营部级视角<br>• **自适应量纲格式化**：区分涨/跌价敞口，`[1, 49]` 吨区间自动降维显示为“吨”，大宗量级以“万吨”去尾零渲染 | • 含清洗明细与内嵌报告页的 `.xlsx` 台账<br>• 业务单位维度 + 客商风险排序维度双栏简报 |
| **⏱️ 逾期销售风控中枢**<br>`utils/logic_XS.py` | 最多 **12 份**“分批次（含 `逾期天数I~VI`）”与“一次性”台账混合盲传；全半角客商名混杂 | • **单次 `ExcelFile` 挂载与表头优先定性**：单次解压复用前 200 行缓存，以 `逾期天数I~VI` 列特征优先于文件名自动分流 `batch / once`，取行级 `max(I..VI)` 聚合逾期天数<br>• **双字典括号归一化实体对齐**：清洗 `U+3000`/`U+00A0` 隐形空白，构建原始键与全半角括号归一化键双哈希表（`mtime` 驱动 `@st.cache_data` 零延迟命中），穿透映射战略/内部/中小客商<br>• **双阈值风险打标与横竖混排编译**：按 `逾期天数/合同执行期 ≥ 0.5` 且 `逾期额/合同额 ≥ 0.5` 判定严重逾期；通过 `WD_SECTION.NEW_PAGE` 在单文档内实现**正文竖排 + 15 列宽幅附表横向分节混排** | • 双底色溯源（`batch` 蓝 / `once` 橙）合并监控表 `.xlsx`<br>• 分级催收通报文本<br>• 横竖混排出版级 `.docx` 周报 |
| **🛒 逾期采购对齐与盯市引擎**<br>`utils/logic_CG.py` | 最多 **6 份**采购日报多表冗余；需结合实时现货价评估保证金安全垫 | • **多维主键幂等去重与组织重映射**：按 9 维业务复合键去重，正则拆解港口平台（营口/锦州/大连）独立归集<br>• **Mark-to-Market (MTM) 盯市浮亏算子**：向量化计算 `盯市盈亏 = (现货价 - 合同单价) × (逾期额 / 安全单价)`，逐合同及供应商聚合层双重判定 `盈亏金额 > 已收保证金` 敞口风险<br>• **混合字体排版渲染**：正则切分 ASCII 与东亚字符，分别绑定 `Times New Roman` 与 `仿宋_GB2312 / 微软雅黑` 及带圈序号（`①~㊿`） | • 25 列标准化采购监控台账 `.xlsx`<br>• 网页即时通报摘要<br>• 含 16 列精密宽度锁定供应商风险表的 `.docx` 周报 |
| **📊 信用风险管理日报引擎**<br>`utils/logic_credit.py` | 含复杂跨行合并单元格的战略客户通报表；云端 Linux 容器无 Office COM 且公式无缓存值 | • **合并单元格坐标区间解析**：遍历 `ws.merged_cells.ranges` 结合单元格底纹非空特征（`start_color`）提取玉米/粮谷/大豆三大品种线层级结构<br>• **双轨跨平台渲染降级**：Windows 环境通过隔离态 `DispatchEx` COM 实例原生导出 A4 PDF；Linux 云端自动切换至 **双工作簿并发挂载（`data_only=True/False`）+ 基于 `ast` 抽象语法树的安全四则公式自求值器** 补全未缓存公式，再由 Matplotlib 按合并网格与数字格式 1:1 栅格化输出 `350 DPI` 高清监控图 | • 三大品种线主题卡片预览<br>• 标准公文 `.docx` 日报<br>• 外部赊销限额与正大额度监控 PDF / 高清 PNG |
| **📋 预付款合并与台账自续写**<br>`utils/logic_prepay.py` | 多品种周报表（支持双行复合表头）+ 历史周度明细汇总台账 | • **双行复合表头打分与样式克隆**：识别主表头与账龄子表头（`1-10天` 等），自动更新截止周三日期并注入 `=SUBTOTAL(9,...)` / `=SUBTOTAL(103,...)` 动态公式<br>• **性质分流与历史台账首空行探针**：按预付性质自动拆解构建“政策性保证金”与“货款”独立 Sheet；扫描历史汇总表 `data` 页定位各指标列首个空单元格回写当期值，自动提取上期基数计算环比增减率 | • 合并主表 + 保证金/货款子表 `.xlsx`<br>• 自动续写当期记录的历史周度汇总 `.xlsx`<br>• 标准公文 `.docx` 预付周报 |
| **📝 逾期赊销三表联动引擎**<br>`utils/logic_credit_sale.py` | 赊销日报 + 逾期明细汇总 + 历史数据汇总 3 表耦合；备注字段非结构化；节假日历史周断档 | • **单次反序列化多阶段共享**：`wb_daily_data` 一次解析贯穿明细扫描、额度提取、海大专项与经营部结构表 4 大阶段<br>• **非结构化备注正则 NLP 提取**：多模式正则状态机从自由文本中抽离“实际逾期/曾逾期/剩余逾期”金额、天数及正反向“回清日期”<br>• **时间序列“向上动态追溯”算法**：基于基准周定位目标行，遇节假日空行自动向上逆向回溯最近有效非空基期并红字回填断档，联动重算周环比、年同比、百分点（PPT）变化及年度 Top10 逾期集团榜 | • 多表单（余额对比/逾期对比/外部余额）自动回填的 `.xlsx`<br>• 含双层跨列合并表头与 Top10 榜单的 `.docx` 周报 |

---

## 3. 核心工程突破（Hardcore Engineering）

### 3.1 MS Word / WPS 跨平台像素级 OpenXML 防火墙
`python-docx` 默认生成的表格依赖自动列宽，在国产 WPS Office 的排版引擎中极易发生列宽坍塌与挤压变形。本仓库通过直接操纵底层 OpenXML (`lxml` OxmlElement) 实现三重物理锁定：
1. **布局模式硬锁定**：显式清理旧节点并注入 `<w:tblLayout w:type="fixed"/>` 禁用自适应伸缩；
2. **全局网格定义**：按厘米转 Twips（`1 cm ≈ 567 dxa`）重建 `<w:tblGrid><w:gridCol w:w="..."/></w:tblGrid>`；
3. **逐格物理宽度与跨页表头**：遍历所有行与合并后的单元格，逐一注入 `<w:tcW w:w="..." w:type="dxa"/>`（WPS 核心依赖标签）及 `<w:tblHeader w:val="true"/>`，实现 MS Word 与 WPS 双端零误差一致渲染。

### 3.2 Linux 云端无 Office 环境的 AST 公式自求值与物理网格渲染
针对 Streamlit Cloud (Linux) 无法调用 Windows Excel COM 组件，且上游未保存缓存值的公式单元格在 `openpyxl(data_only=True)` 下读取为 `None` / `0` 的痛点：
- 并发挂载**数值态**与**公式态**双工作簿，将 `IFERROR`、`SUM(A1:B5)`、`SUBTOTAL`、`ROW()` 动态展开为算术表达式；
- 摒弃存在注入隐患的裸 `eval()`，构建基于 Python 标准库 `ast` 的**纯算术语法树安全求值器**（仅放行 `Constant`、`BinOp`、`UnaryOp` 四则节点，原生兼容科学计数法与零除保护）；
- 使用 `@functools.lru_cache` 缓存中文字体度量，通过 Matplotlib `patches.Rectangle` 按合并单元格拓扑与百分比/千分位格式 1:1 矢量绘制 `350 DPI` 监控图，兼顾印刷清晰度与低内存峰值。

### 3.3 抗脏数据表头定位与 `mtime` 驱动的主数据缓存
- **隐形字符免疫**：统一剥离 ERP 导出常见的全角空格（`U+3000`）、不间断空格（`U+00A0`）及换行符；
- **全半角符号归一化双哈希匹配**：构建原始客商名与括号归一化客商名双层哈希映射，解决因人工混用 `（）` 与 `()` 导致战略客户集团归属漏配的顽疾；
- **热更新联动缓存**：以 `(filepath, os.path.getmtime)` 作为 `@st.cache_data` 缓存键——常规请求 `0 ms` 内存直出；管理员在线热更新映射表写盘后，`mtime` 变更自动触发缓存穿透刷新。

---

## 4. Serverless 云原生生产架构

在 **0 服务器预算、0 数据库运维** 约束下构建的完整生产闭环：

- **瞬态计算沙箱（Ephemeral Computing）**：全流程文件读写均在 `io.BytesIO` 内存缓冲区完成，业务敏感台账零落盘；`st.session_state` 维护跨交互结果快照，静态 UI 资源经 `@st.cache_data` Base64 内存驻留，彻底消除外部 CDN 依赖与重复磁盘 I/O。
- **配置在线热更新（Hot-Swappable Master Data）**：管理后台通过 `PyGithub` 直连 GitHub REST API，支持《客户关系清单》Schema 强校验、二进制幂等比对、远端 `main` 分支原子更新、60s TTL 缓存即时清理及本地文件三级回退兜底。
- **熔断式无状态遥测（Circuit-Breaker Telemetry）**：独立封装 `utils/stats.py`，通过 Upstash Redis REST API（`POST /incr` & `GET /mget` 单次批量拉取）采集访客会话与 7 大模块调用分布；内置 **2 秒硬超时熔断与本地会话静默降级**，任何网络抖动均不阻塞核心风控计算。
- **无头浏览器保活守护（Headless Keep-Alive）**：`.github/workflows/keep_alive.yml` 基于 GitHub Actions 每小时双半点调度 Headless Puppeteer（配齐 `--disable-dev-shm-usage` 防内存溢出与动态时间戳击穿 CDN 缓存），自动探测休眠状态并执行唤醒点击。

---

## 5. 目录结构（Repository Layout）

```text
EZ-RISK/
├── app.py                        # Streamlit 前端主控、动森双主题引擎、热更新与遥测弹窗
├── requirements.txt              # 精简生产依赖清单
├── 客户关系清单.xlsx              # 客商集团与内部专业化公司映射主数据（支持网页端热更新）
├── .streamlit/
│   └── config.toml               # Streamlit 服务端静态资源配置
├── .github/workflows/
│   └── keep_alive.yml            # GitHub Actions + Puppeteer 容器防休眠定时巡检
├── static/                       # 本地化 UI 静态资源（Nunito 字体族、SVG 底纹、海岛光标与页脚）
└── utils/
    ├── logic_init.py             # 模块 1：初始保证金双期比对、回清追踪与长账龄筛查
    ├── logic_add.py              # 模块 2：追加保证金清洗与总部/大区自适应报告生成
    ├── logic_XS.py               # 模块 3：逾期销售分批/一次性盲传合并与横竖混排周报编译
    ├── logic_CG.py               # 模块 4：逾期采购多表对齐、盯市浮亏与保证金覆盖评估
    ├── logic_credit.py           # 模块 5：信用风险管理日报与跨平台 AST 公式/物理网格渲染
    ├── logic_prepay.py           # 模块 6：预付款多表合并、性质分流与历史汇总表自续写
    ├── logic_credit_sale.py      # 模块 7：逾期赊销三表联动、正则语义提取与向上动态追溯周报
    ├── stats.py                  # Upstash Serverless Redis 无状态使用遥测与静默降级模块
    └── style.py                  # 动森主题卡片富文本高亮渲染组件
```

---

## 6. 本地运行与云端部署（Quick Start & Secrets）

### 本地启动
```bash
pip install -r requirements.txt
streamlit run app.py
```

### Streamlit Cloud `Secrets` 可选配置
在本地 `.streamlit/secrets.toml`（已被 `.gitignore` 保护）或 Streamlit Cloud `App settings -> Secrets` 中按需配置（未配置时系统核心 7 大模块及本地清单备份下载均可开箱即用、自动静默降级）：

```toml
# 管理面板通行证（未配置时回退至默认口令）
ADMIN_PASSWORD = "your_strong_password"

# 网页端在线持久化热更新《客户关系清单.xlsx》至 GitHub 仓库
GITHUB_TOKEN = "ghp_xxxxxxxxxxxxxxxxxxxx"
GITHUB_REPO = "Xuyingz99/EZ-RISK"

# Upstash Serverless Redis 持久化访问与模块调用统计
UPSTASH_REDIS_REST_URL = "https://xxxxxx.upstash.io"
UPSTASH_REDIS_REST_TOKEN = "AXxxxxxxxxxxxxxxxxxx"
```

---

## Author

Designed & Engineered by **Xuyingzhe**
