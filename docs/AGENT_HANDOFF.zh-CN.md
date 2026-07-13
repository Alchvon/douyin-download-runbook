# 给其他 Agent 的执行指令：抖音作者主页小批量下载

## 任务目标

在作者授权范围内，从指定抖音作者主页下载最近 5 条公开视频，试运行成功后可重新登录并增量扩大到 10 条。下载完成后，只在专用输出目录中保留通过深度解码验证的 MP4，删除 JSON、JSONL、临时文件和空目录，并清除本机临时 Cookie。

## 输入参数

执行前由委托人填写：

- 作者主页 URL：<填写>
- 作者名称：<填写>
- 试运行条数：5
- 专用输出目录：<绝对路径；不得是桌面、文档、下载、OneDrive 根或项目目录>
- 授权说明：<填写>
- 是否允许临时在本机保存 Cookie：<必须明确允许>

项目目录：

~~~~text
C:\Tools\jiji-douyin-downloader
~~~~

已审计项目提交：

~~~~text
bfd3caece067c789579590471e5316e25bd1c5b3
~~~~

## 不可违反的约束

1. 不自动输入、读取、记录或转发账号密码、短信验证码、二维码或 Cookie 值。
2. Cookie 登录必须由用户本人在独立 Edge 窗口完成。
3. 不下载私密、付费或受访问控制的内容，不绕过验证码或访问控制。
4. 不开启 browser_fallback，不使用 --no-sandbox，不启用通知、评论、转写或第三方解析服务。
5. 首次保持 number.post=5、thread=1、rate_limit=1。
6. 不把 Cookie 值打印到终端、回复、日志或 Git diff；只允许报告 Cookie 字段是否存在及字段数量。
7. 不在验证失败时删除文件。
8. 清理前必须先执行预览，核对配置解析出的绝对输出路径。
9. 只允许清理配置 path 指向的专用输出目录；不得清理其他目录。
10. 最终回复不得声称“无水印”已得到程序保证；必须报告人工抽查结果或注明尚未人工确认。

## 执行步骤

### 1. 环境和源代码检查

~~~~powershell
Set-Location "C:\Tools\jiji-douyin-downloader"
git rev-parse HEAD
.\.venv\Scripts\python.exe --version
~~~~

确认提交与上方一致，虚拟环境存在。检查工作区时保留用户已有改动，不做 reset 或 checkout 覆盖。

### 2. 创建或修改任务配置

以 trial- 开头命名，例如 trial-author.yml。使用以下配置：

~~~~yaml
link:
  - "<作者主页 URL>"
path: "<专用输出目录，建议使用正斜杠>"
mode:
  - post
number:
  post: 5
thread: 1
retry_times: 2
rate_limit: 1
proxy: ""
database: true
database_path: "trial-author.db"
download_pinned: false
increase:
  post: false
folderstyle: false
filename_template: "{date}_{id}"
music: false
cover: false
avatar: false
json: false
comments:
  enabled: false
transcript:
  enabled: false
notifications:
  enabled: false
auto_cookie: false
cookies: {}
browser_fallback:
  enabled: false
progress:
  quiet_logs: false
~~~~

确认配置文件受 .gitignore 保护：

~~~~powershell
git check-ignore -v .\trial-author.yml
~~~~

若没有输出，先补充 trial-*.yml、trial-*.yaml、.cookies.json 和 config/cookies.json 的忽略规则，再获取 Cookie。

### 3. 用户手动登录

在已获得“允许本机临时保存 Cookie”的明确授权后执行：

~~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\login-douyin.ps1 -ConfigPath .\trial-author.yml
~~~~

暂停并让用户本人在 Edge 登录。主页显示账号后，请用户回终端按 Enter。不得通过自动化填写凭证或验证码。

只可做以下非敏感确认：

- .cookies.json 是否存在。
- 配置 cookies 是否为非空字典。
- 必需 Cookie 键是否缺失。

不得显示值。

### 4. 下载

~~~~powershell
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
.\.venv\Scripts\python.exe .\run.py -c .\trial-author.yml --show-warnings
~~~~

记录 Total、Success、Failed。若因空 200、反爬或 Cookie 失效而失败，只在分析原因后重试；不要连续循环请求或提高并发。

若出现路径过长，必须保持：

~~~~yaml
folderstyle: false
filename_template: "{date}_{id}"
~~~~

并缩短输出根路径。

### 5. 清理预览

~~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\finalize-mp4.ps1 -ConfigPath .\trial-author.yml
~~~~

核对输出中的 Configured download root 与任务输入完全一致。记录：

- quick_metadata 的 mp4_count、valid_count、invalid_count。
- 待删非 MP4 数量。
- 删除非 MP4 后将变空并被删除的目录数量。

预览命令不删除任何文件。

### 6. 深度验证并清理

只有当预览路径正确、invalid_count=0 时执行：

~~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\finalize-mp4.ps1 -ConfigPath .\trial-author.yml -DeepValidation -ConfirmCleanup
~~~~

该步骤必须先完整解码所有音视频流。任一文件失败时工具应 fail-closed，不执行删除。

成功后必须满足：

- validation_mode=deep_decode。
- valid_count=计划 MP4 数量。
- invalid_count=0。
- RemainingNonMp4Files=0。
- RemainingEmptyDirectories=0。

### 7. 清除本机 Cookie

~~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\clear-douyin-session.ps1 -ConfigPath .\trial-author.yml
~~~~

检查：

~~~~powershell
Test-Path .\.cookies.json
Select-String -Path .\trial-author.yml -Pattern "^cookies: \{\}$"
~~~~

第一项必须为 False，第二项必须匹配。说明“本机 Cookie 文件已清除”，不要表述为服务端会话已撤销。若账号安全要求更高，提示用户在抖音中手动退出或撤销设备会话。

### 8. 人工抽查

随机检查至少 2 个视频的开头、中间、结尾：

- 可播放。
- 声画同步。
- 分辨率、方向正常。
- 观察是否带水印。

Agent 无法从文件结构校验推出“无水印”，除非实际查看了画面。
### 9. 从 5 条增量扩大到 10 条

先把 number.post 改为 10。由于第 7 步已经清除 Cookie，必须重新执行用户手动登录、下载、预览、深度验证清理、Cookie 清除和人工抽查，不能直接复用已清空的 cookies。

复用数据库时常见结果为 Total=10、Success=5、Skipped=5、Failed=0。按增量规则验收：Failed=0、Success+Skipped=Total、所有 Skipped 的本地 MP4 存在，最终目录共有 10 个通过深度验证的 MP4。

## 失败处理

- Cookie/空响应：重新进行一次用户手动登录，等待主页加载稳定后再确认。
- 编码错误：设置 PYTHONUTF8 和 PYTHONIOENCODING。
- 路径错误：缩短根目录，禁用标题文件夹，使用日期加作品 ID。
- 磁盘不足：停止下载并报告，不删除现有有效文件。
- 深度校验失败：停止清理，列出失败文件路径，重新下载或请求用户决定。
- 收尾工具拒绝目录：新建专用普通目录，不削弱脚本边界检查。
- 平台接口变化：报告具体错误和已验证事实，不尝试绕过验证码、登录限制或访问控制。

## 最终报告模板

~~~~text
作者主页：
授权范围：
Total / Success / Skipped / Failed：
MP4 数量：
深度校验 valid / invalid：
总字节数：
总时长：
分辨率 / FPS：
非 MP4 剩余：
空目录剩余：
输出绝对路径：
本机 Cookie 文件已清除：是/否
人工抽查水印：
人工抽查声画：
项目提交：
异常或限制：
~~~~

## 完成条件

只有首次下载满足 Success=Total、Failed=0，或增量下载满足 Failed=0、Success+Skipped=Total 且跳过文件本地存在，同时最终 MP4 数量达标、深度验证全通过、下载目录只剩 MP4、空目录为 0、本机 Cookie 已清除，并已报告人工抽查结果时，任务才算完成。