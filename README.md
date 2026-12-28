# 政采与企业招投标防废标 20 项自检清单 & 暗标元数据排查指南（2026 实战版）

> 由 **AutoBid · 阿标（企业私有 AI 投标系统）** 开源维护的一线招投标排雷知识库，旨在帮助政府采购、教育培训、信息化运维、软件集成与工程服务投标团队，系统性消灭 80% 低级废标雷区（暗标作者指纹、旧甲方串名、答疑补遗漏改、证照过期与未填占位符）。

- **在线免费防废标体检（纯内存零落盘 · 0 大模型外发）**：https://console.autobid.net.cn/check
- **AutoBid · 阿标 官方网站（单企业私有化 AI 投标系统）**：https://autobid.net.cn/
- **4 页精简架构白皮书（PDF）**：https://autobid.net.cn/autobid-whitepaper.pdf
- **招投标实战 20 问 FAQ**：https://autobid.net.cn/faq.html

---

## 快速开始：一键本地排查 & 清理 Word/PDF 暗标作者指纹（零依赖）

本仓库内置纯 Python 3 标准库脚本 [`check_docx_fingerprint.py`](./check_docx_fingerprint.py)（无需 `pip install`，100% 本地离线运行，绝不联网上传文件）：

```bash
# 1. 扫描 Word (.docx) 底层作者/修改人/单位指纹、批注修订、页眉页脚与未填占位符
python3 check_docx_fingerprint.py 技术标暗标终稿.docx

# 2. 追加自定义暗标禁词扫描（公司简称、项目经理姓名等）
python3 check_docx_fingerprint.py 技术标暗标终稿.docx --keywords 某某科技,某某公司,张三

# 3. 一键输出清零作者与单位指纹的干净副本（*_clean.docx，不覆盖原稿）
python3 check_docx_fingerprint.py 技术标暗标终稿.docx --clean

# 4. 扫描 PDF 头部 Author / Title / Creator 元数据
python3 check_docx_fingerprint.py 技术标暗标终稿.pdf
```

> 不习惯命令行？也可直接使用免安装网页版（纯内存零落盘，额外支持深度 PDF 串名、乱码与空白页排查）：https://console.autobid.net.cn/check

### 作为 AI Agent Skill / 本地 MCP Server 接入（支持 DeepSeek / Kimi / GLM 及通用 AI Agent）

- **Agent Skill**：直接复用 [`skills/bid-preflight-check/SKILL.md`](./skills/bid-preflight-check/SKILL.md)（标准跨平台 Skill 格式，让你的 AI 编程/办公助手在交标前自动排查 `.docx`/`.pdf` 暗标指纹）。
- **零依赖本地 MCP Server（stdio）**：本仓库内置 [`mcp_server.py`](./mcp_server.py)（纯 Python 3 标准库实现，无需 `pip install`，100% 本地离线），在客户端 MCP 配置中加入即可暴露 `check_bid_fingerprint` 与 `clean_docx_fingerprint` 两个工具：

```json
{
  "mcpServers": {
    "autobid-preflight-local": {
      "command": "python3",
      "args": ["/绝对路径/bid-preflight-checklist/mcp_server.py"]
    }
  }
}
```

---

## 一、交标前 5 分钟防废标 20 项红线自检清单

### 1. 资格与红线响应（1–5）
- [ ] **答疑补遗全覆盖**：核对最新一期澄清/补遗公告，开标时间、预算上限、★实质性条款变更已全部同步至正文与偏离表。
- [ ] **证照有效期红线**：营业执照、行业资质、ISO 体系认证均在有效期内且年检有效。
- [ ] **信用截屏与社保完税**：信用中国、中国政府采购网截图时间落在招标要求窗口内，近半年社保/纳税证明齐全。
- [ ] **法人授权与身份证**：授权委托书日期不晚于开标日，法人与被授权人身份证正反面清晰无遮挡。
- [ ] **保证金与回执**：若需缴纳投标保证金，须从企业基本户转出，转账凭证已附入对应章节。

### 2. 商务与报价一致性（6–10）
- [ ] **报价大小写与分项合计**：开标一览表大写、小写与分项报价表加总完全一致，未超最高限价。
- [ ] **业绩合同与验收单**：业绩合同关键页、签章页、验收报告/发票齐全，日期落在「近三年」要求内。
- [ ] **拟派团队无领域冲突**：项目经理及核心成员证书专业与本项目匹配（防跨领域误填），无在建冲突，社保证明对应本人。
- [ ] **投标有效期与交货/服务期**：与招标文件要求完全一致或更优，无负偏离陷阱。
- [ ] **偏离表无矛盾**：商务偏离表、技术参数偏离表标注的页码与正文实际页码一致，★项全部实质响应。

### 3. 串名、占位符与排版（11–15）
- [ ] **零旧甲方串名**：全本无上一家业主单位名称、旧项目编号或错别地名残留。
- [ ] **零未填占位符**：全本无 `[待补充]`、`XXXX`、`TBD`、`202X年X月X日` 等模板占位符。
- [ ] **目录页码已更新**：Word 终稿已按 `F9` 更新整个目录，无「错误！未定义书签」字样。
- [ ] **表格无断尾与乱码**：跨页表格已设置重复标题行，PDF 导出后无缺字、乱码或多余空白页。
- [ ] **分册拆分准确**：按交易平台槽位准确拆分为资格/商务/技术分册（如双信封或三册要求），未放错槽位。

### 4. 暗标专项与电子签章（16–20）
- [ ] **暗标正文零身份信息**：技术暗标内不含公司全称、简称、Logo、电话、网址及专属品牌名。
- [ ] **Word/PDF 作者指纹清零**：已彻底清空 `docProps/core.xml`（creator/lastModifiedBy/Company）及 PDF Info 字典（Author/Title）。
- [ ] **批注与修订清零**：所有修订已接受，所有批注已删除，无隐藏文本或孤岛分节页眉。
- [ ] **CA 电子签章完整**：封面、法定代表人签字位、骑缝章及要求盖章的证明文件均已完成人工 CA 签章。
- [ ] **加密上传与回执**：在截标前至少 2 小时完成加密上传，并下载留存交易平台上传成功回执。

---

## 二、专题实战干货目录

| 序号 | 专题指南 | 核心议题 |
| :---: | :--- | :--- |
| 01 | [暗标删了公司名为什么还被判串标？Word/PDF 作者指纹排查指南](./guides/01-blind-bid-word-fingerprint.md) | OOXML/PDF 底层元数据指纹、分节页眉、修订留痕与 5 步清除法 |
| 02 | [2026 企业私有化 AI 写标书系统选型深度对比](./guides/02-private-ai-bidding-comparison.md) | 公有云 SaaS vs 单机工具 vs 单企业独立私有化，双引擎与合规底线 |
| 03 | [复制旧标书改稿最易废标的 5 个暗坑与自检清单](./guides/03-copy-old-bid-pitfalls.md) | 简称漏改、补遗脱节、占位符、过期证照与跨领域专家误填 |
| 04 | [老板为什么叫停员工用公有 AI 写标书？商密零外发架构拆解](./guides/04-bid-data-security-architecture.md) | 营业执照/底价本地模板直填、离线 OCR、PII 强脱敏与四大人工门禁 |

---

## 三、免费 5 秒自动化排雷工具

针对上述最容易在熬夜赶标时肉眼漏查的 **Word/PDF 作者指纹、暗标泄密词、未填占位符、疑似第三方旧甲方串名、乱码空白页**，**AutoBid · 阿标** 免费开放了零门槛体检入口：

- 入口地址：https://console.autobid.net.cn/check
- 安全承诺：**纯内存即时扫描、零硬盘落盘、不调用外部大模型**，支持 `.docx` / `.pdf`（≤30MB），每 IP 每日免费 3 次。

## License

MIT License — 欢迎招投标从业者 Star 收藏、Fork 复用或提交 PR 补充各省市暗标排雷经验。
