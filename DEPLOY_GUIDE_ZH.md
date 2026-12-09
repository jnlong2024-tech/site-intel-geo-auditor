# 上架到 Apify Store 极简操作指南（零信用卡）

你拿到的这个压缩包是一个完整、可直接部署的 Apify Python Actor 项目。等你的 PayPal 注册好后，按下面 4 步即可上线开始赚取分成：

## 第 1 步：免费注册 Apify 账号
1. 访问 [Apify Console](https://console.apify.com/)，用 GitHub 或邮箱免费注册（不需要绑定信用卡）。

## 第 2 步：上传代码并构建（两种方式任选其一）
* **方式 A（推荐，最简单）：通过 GitHub 导入**
  1. 在你的 GitHub 新建一个仓库（公开或私有均可），把压缩包解压后的所有文件上传进去。
  2. 在 Apify Console 左侧点击 **Actors -> Develop new -> Import from GitHub**，选择该仓库。
  3. 点击右上角 **Build**，等待约 1–2 分钟显示 `Succeeded` 即可。
* **方式 B：直接在网页编辑器粘贴**
  1. 在 Apify Console 点击 **Actors -> Develop new -> Start from scratch (Python)**。
  2. 将压缩包内的 `.actor/actor.json`、`.actor/input_schema.json`、`Dockerfile`、`requirements.txt`、`src/analyzer.py`、`src/main.py`、`src/__main__.py` 和 `README.md` 对应替换进去，然后点击 **Build**。

## 第 3 步：测试运行 & 配置按事件收费（Pay-Per-Event）
1. Build 成功后，在 **Input** 页面直接点 **Start** 用默认网址（`apify.com`、`openai.com`）跑一次，确认 **Output** 里正常输出了 JSON 评分、技术栈和联系方式。
2. 进入该 Actor 的 **Publication / Monetization** 页面：
   * 勾选 **Publish to Apify Store**（分类选 `AI`、`SEO tools` 或 `Lead generation`）。
   * 定价模式选择 **Pay per event (PPE)**：
     * 保留默认的 `apify-actor-start`（`$0.00005`）
     * 添加自定义事件，Event name 必须严格填写：`site-audited`（与代码中的 `charged_event_name="site-audited"` 一致）
     * 建议单价：`$0.005`（即每分析 1,000 个网站收费 `$5`，由于代码不启动浏览器，平台算力成本极低，利润率非常高）。
3. 点击发布，通常很快就会出现在 Apify Store，并自动支持 AI Agent 通过 MCP 调用。

## 第 4 步：绑定 PayPal 收款
1. 在 Apify Console 左侧进入 **Development -> Insights -> Payouts**。
2. 点击 **Verify identity** 上传身份证或驾照原件照片完成实名认证（KYC）。
3. 在 **Billing details** 中选择 **PayPal** 并填入你刚注册的 PayPal 邮箱。
4. 账户收益满 `$20` 后，平台会在每月 11 日生成账单、21–25 日自动打款到你的 PayPal。
