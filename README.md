# 欧洲设计师职位看板

包含 PWA 主屏幕配置、13 个初始精选职位（含 allO Technology 等）以及全源广撒网每日自动抓取脚本。

## 部署步骤（网页端上传，无需命令行）

1. 在 GitHub 新建一个 **Public** 空仓库（例如 `europe-design-jobs`）。
2. 解压本压缩包，进入 `europe-design-jobs` 文件夹。
3. 在 GitHub 仓库页面点击 **uploading an existing file**，将里面的文件和子目录（`index.html`、`jobs.json`、`manifest.json`、`sw.js`、`icons/`、`scripts/`、`.github/`）全部拖入上传并 Commit。
   - **注意**：macOS / Windows 默认可能会隐藏 `.github` 目录，上传前请确认显示隐藏文件，或在 GitHub 网页端手动新建 `.github/workflows/update-jobs.yml`。
4. 进入 **Settings → Actions → General → Workflow permissions**，选择 **Read and write permissions** 并 **Save**。
5. 进入 **Actions → Update Design Jobs → Run workflow** 手动触发一次全量抓取。
6. 进入 **Settings → Pages → Build and deployment**，Source 选 **Deploy from a branch**，Branch 选 **main / (root)** 并 **Save**。
