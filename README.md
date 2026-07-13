# Douyin Download Runbook

一套面向 Windows 的抖音作者主页小批量下载操作手册与安全辅助工具，适用于已经获得作者授权的公开视频归档任务。

本仓库不是独立下载器，也不包含抖音接口实现。它作为开源项目 jiji262/douyin-downloader 的安全操作层，提供：

- IT 小白可照做的中文教程。
- 可直接交给其他 Agent 的执行协议。
- 用户本人手动登录的 Edge Cookie 获取脚本。
- 快速元数据检查和 ffmpeg 全流深度解码验证。
- 先预览、再显式确认的 fail-closed 清理工具。
- 下载完成后的本机 Cookie 清理工具。
- Windows 路径长度、危险目录和 junction/reparse point 防护。

## 重要边界

只可用于本人拥有或已获作者明确授权的内容。

不得用于：

- 私密、付费或受访问控制的内容。
- 绕过验证码、登录限制或平台访问控制。
- 未经授权的转载、商业使用或素材再分发。
- 自动填写密码、短信验证码或其他账号凭据。

接口返回的文件不保证始终无水印。“是否无水印”必须人工查看画面确认。

本项目与抖音或字节跳动无隶属、合作或认可关系。网页接口可能随平台更新而失效，使用者需自行遵守适用法律、平台条款和授权范围。

## 目录结构

~~~~text
docs/
  DOUYIN_BATCH_DOWNLOAD_SOP.zh-CN.md
  AGENT_HANDOFF.zh-CN.md
overlay/
  login-douyin.ps1
  finalize-mp4.ps1
  clear-douyin-session.ps1
  trial-template.yml
  gitignore-snippet.txt
  tools/
    edge_cookie_fetcher.py
    validate_mp4s.py
    config_output_root.py
    clear_douyin_session.py
~~~~

## 前置条件

- Windows 10 或 Windows 11。
- PowerShell 5.1 或更高版本。
- Python 3.9～3.12。
- Microsoft Edge。
- Git。
- 上游项目 jiji262/douyin-downloader。
- 用户拥有相应内容的下载授权。

本仓库按上游提交进行验证：

~~~~text
bfd3caece067c789579590471e5316e25bd1c5b3
~~~~

## 快速开始

### 1. 克隆上游项目

~~~~powershell
git clone https://github.com/jiji262/douyin-downloader.git C:\Tools\jiji-douyin-downloader
Set-Location C:\Tools\jiji-douyin-downloader
git checkout bfd3caece067c789579590471e5316e25bd1c5b3
~~~~

### 2. 创建 Python 环境

~~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
.\.venv\Scripts\python.exe -m pip install playwright
~~~~

配套登录脚本直接调用本机 Edge，一般不需要下载 Playwright Chromium。若改用上游 cookie_fetcher，再执行：

~~~~powershell
.\.venv\Scripts\python.exe -m playwright install chromium
~~~~

### 3. 复制安全操作层

克隆本仓库后，在本仓库目录运行：

~~~~powershell
Copy-Item -Path .\overlay\* -Destination C:\Tools\jiji-douyin-downloader -Recurse -Force
~~~~

进入上游项目并创建任务配置：

~~~~powershell
Set-Location C:\Tools\jiji-douyin-downloader
Copy-Item .\trial-template.yml .\trial-task.yml
notepad .\trial-task.yml
~~~~

只填写作者主页 URL 和专用输出目录。第一次保持 5 条、单线程、每秒最多一次请求。

### 4. 用户本人手动登录

~~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\login-douyin.ps1 -ConfigPath .\trial-task.yml
~~~~

密码、短信验证码和二维码只应在抖音页面中由用户本人处理。Cookie 值不得粘贴到聊天、工单、日志或 GitHub Issue。

### 5. 下载

~~~~powershell
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
.\.venv\Scripts\python.exe .\run.py -c .\trial-task.yml --show-warnings
~~~~

### 6. 预览清理范围

~~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\finalize-mp4.ps1 -ConfigPath .\trial-task.yml
~~~~

这一步只验证和预览，不删除文件。必须核对屏幕显示的绝对输出路径。

### 7. 全流深度验证并清理

**警告：确认命令会永久删除配置指定目录中的全部非 MP4 文件。必须先完成第 6 步预览，并使用专用输出目录。**

~~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\finalize-mp4.ps1 -ConfigPath .\trial-task.yml -DeepValidation -ConfirmCleanup
~~~~

只有所有 MP4 都通过 ffmpeg 全流解码后，工具才会删除专用输出目录中的非 MP4 文件和空目录。

### 8. 清除本机 Cookie

~~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\clear-douyin-session.ps1 -ConfigPath .\trial-task.yml
~~~~

这只清除本机文件，不等于撤销服务器端登录会话。必要时还应在抖音中手动退出或撤销设备会话。

## 完整文档

- [IT 小白完整教程](docs/DOUYIN_BATCH_DOWNLOAD_SOP.zh-CN.md)
- [Agent 执行与交付协议](docs/AGENT_HANDOFF.zh-CN.md)
- [安全政策](SECURITY.md)
- [上游归属与第三方声明](THIRD_PARTY_NOTICES.md)

## 已验证行为

- 预览模式不删除任何文件。
- 无效 MP4 会阻止全部清理操作。
- 深度模式会解码所有视频流和音频流。
- 只有显式提供 ConfirmCleanup 后才执行删除。
- 删除范围必须来自项目内 YAML 配置的 path。
- 盘符根、用户根、桌面、文档、下载、OneDrive 根和项目目录会被拒绝。
- 输出路径自身或任一父级包含 junction、符号链接或 reparse point 时会被拒绝。
- Cookie 清理不会打印 Cookie 值。

实际试运行使用 5 个公开视频完成验证：全部通过深度解码，清理后非 MP4 文件与空目录均为 0。仓库不包含这些视频、作者信息或 Cookie。

## 安全建议

- 使用低权限、非核心账号。
- 每次只在专用输出目录中操作。
- 先试 5 条，稳定后再扩大到 10 条。
- 保持 thread=1 和 rate_limit=1。
- 下载结束后立即清除本机 Cookie。
- 不要把任务 YAML、Cookie 文件、数据库或视频提交到 Git。

## License

本仓库新增的文档和辅助脚本采用 MIT License。上游项目及其许可证归原作者所有，详见 THIRD_PARTY_NOTICES.md。