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

## 2. 七大风控引擎能力与架构代差矩阵

| 模块与风控建制 | 核心业务职能 | 工程优势与传统工具代差 (`vs. BI / Power Query / VBA`) | 标准化编译产物 |
| :--- | :--- | :--- | :--- |
| **📈 初始保证金监控**<br>*事前准入 · 跨期核销* | 双期保证金台账自动化对账、历史逾期归因继承、当期销账识别与长账龄挂账预警 | **对比 `PQ / VLOOKUP` 静态表关联**：摆脱对固定文件名与规范表头的依赖，支持多格式日期盲传与前导空行自清洗；通过跨期主键集合差集运算，自动捕获传统单表透视无法感知的**“上期逾期、当期回清”隐性销账流**，并以 `180d / 365d` 双周期向量掩码分层锁定长期未决合同。 | • 多页签条件染色台账 `.xlsx`<br>• 分经营部标准催收报文<br>• 跨期销账与长账龄审计卡片 |
| **📉 追加保证金监控**<br>*事中盯市 · 层级路由* | 存续合同追保敞口清洗、涨跌价风险分类聚合及总部/大区双视角决策简报生成 | **对比 `BI` 固定看板与硬编码模板**：内置**组织维度基数感知路由**——无需人工切换模板，系统依据有效大区基数自动在“总部全局汇总”与“单大区经营部下钻”两套报告拓扑间动态切换；支持 `[1, 49]` 吨至万吨动态量纲跃迁，并逐格无损克隆源表视觉样式。 | • 含内嵌报告页的追保台账 `.xlsx`<br>• 业务单位与分客户风险双栏简报 |
| **⏱️ 逾期销售履约中枢**<br>*下游提货 · 实体穿透* | 多源异构逾期提货数据归并、客商集团股权穿透归类及多维风险评级周报编译 | **对比 `Power Query` 刚性 Schema 约束**：突破传统 ETL 要求多表列结构严格一致的限制，单次挂载内存句柄即可混合盲传分批次（`I~VI` 期）与一次性异构台账；基于 `mtime` 热更新缓存驱动**全半角括号双哈希归一化匹配**消除战略客商漏配，并通过底层 OpenXML 编译**单文档正文竖排 + 15 列宽表横排**分节公文。 | • 双色溯源合并监控台账 `.xlsx`<br>• 分级催收通报报文<br>• 横竖分节混排正式周报 `.docx` |
| **🛒 逾期采购与盯市评估**<br>*上游交货 · 敞口量化* | 多表采购日报幂等对齐、特殊港口组织重映射及违约涨价风险敞口压力测试 | **对比静态汇总表与手工盈亏测算**：采用 9 维业务复合主键消除多源冗余，自动剥离重映射港口平台组织；内嵌 **Mark-to-Market (`MTM`) 盯市算子**，实时联动现货市价与合同单价向量化测算违约浮亏，在合同级与供应商级双重判定已收保证金安全垫覆盖率。 | • 25 列标准化采购监控台账 `.xlsx`<br>• 网页即时风险通报摘要<br>• 含 16 列定宽风险矩阵的 `.docx` 报告 |
| **📊 信用风险管理日报**<br>*战略授信 · 跨端渲染* | 战略客户跨品种线逾期提炼、外部授信限额及专项额度监控表高保真分发 | **对比本地 `VBA` 强绑定 Windows Office**：直接解析跨行合并单元格拓扑区间与底纹特征生成三品种线标准公文；构建**跨操作系统双轨渲染引擎**——Windows 走隔离态 `DispatchEx` COM 原生导 PDF，Linux 云端自动降级为**双工作簿并发挂载 + Python `ast` 语法树安全公式自求值 + `350 DPI` 物理网格栅格化**，彻底解除服务端 Office 依赖。 | • 三品种线分级预警预览卡<br>• 标准公文格式日报 `.docx`<br>• 授信限额监控 PDF / 高清长图 |
| **📋 预付款全景与台账续写**<br>*资金占用 · 序列自维护* | 多品种预付周报合并、保证金/货款性质分流及历史周度时间序列自动续写 | **对比人工维护历史底表与公式拖拽**：支持双行复合表头自适应评分对齐并动态注入 `SUBTOTAL` 聚合公式；按业务性质自动拆解政策性保证金与货款子表，通过**时间序列首空行探针**在历史汇总表中原子追加当期快照，闭环完成跨周环比联算。 | • 合并主表与性质分流子表 `.xlsx`<br>• 自动续写当期快照的历史汇总 `.xlsx`<br>• 标准公文预付周报 `.docx` |
| **📝 逾期赊销周报引擎**<br>*授信账龄 · 语义与时序修复* | 日报、逾期汇总与历史台账三表联动核算、非结构化催收备注解析与同环比复盘 | **对比 `BI` 止步图表与传统公式无法解析自由文本**：单次反序列化跨 4 阶段共享工作簿句柄；通过**多模式正则状态机**直接从非结构化业务备注中抽离实际逾期、历史曾逾期及回清节点；针对节假日台账断档设计**时间序列“向上动态追溯”算法**自动回补有效基期，配合 `<w:tcW>` 物理列宽锁输出 MS Word 与 WPS 双端零坍塌的复合表头周报。 | • 三对比页签自动回填的汇总 `.xlsx`<br>• 含双层跨列合并表头与年度十大逾期客商榜的 `.docx` 周报 |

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
