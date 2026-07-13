# 抖音主页批量下载 SOP（Windows）

适用场景：你已获得作者授权，需要从一个抖音作者主页试运行下载 5～10 个公开视频，并在结束后只保留可用的 MP4 文件。

本教程包含两条路线：

- 当前电脑已经部署好项目：直接按“快速执行”操作。
- 另一台 Windows 电脑从零开始：按“从零安装”操作。

本流程已在 5 个获授权的公开视频上完成真实试运行：全部通过深度解码；清理后下载目录内有 5 个 MP4、0 个其他文件、0 个空目录。

## 一、先读这 6 条

1. 只下载你本人拥有或已获作者明确授权的内容，不要下载私密、付费或受访问控制的内容。
2. 本方案使用非官方网页接口，抖音改版后可能暂时失效，也可能触发风控。先试 5 条，成功后再扩大。
3. “无水印”不是绝对保证。程序会优先保存接口返回的原视频地址，但最终仍需人工抽查画面。
4. Cookie 相当于一段临时登录凭证。不要发到聊天、邮件、工单或截图中，不要提交到 Git。
5. 使用专门的下载目录，例如 D:/DouyinDownloads/作者名。不要把桌面、文档、下载、OneDrive 根目录或项目目录直接设为输出目录。
6. 不需要以管理员身份运行 PowerShell，也不要开启项目的浏览器回退模式或 --no-sandbox。

## 二、全流程总览

主页网址 → 填写安全配置 → 手动登录并临时保存 Cookie → 下载 5 条 → 查看成功/失败统计 → 基础预览 → 深度解码验证 → 删除 JSON 等非 MP4 与空目录 → 清除本机 Cookie → 人工抽查视频

## 三、当前电脑快速执行

### 第 1 步：准备主页网址和专用目录

主页网址应类似：

~~~~text
https://www.douyin.com/user/一串用户标识
~~~~

不要使用单个视频的分享短链作为“主页批量下载”的输入。

建议为每次任务新建一个专用输出目录，例如：

~~~~text
D:/DouyinDownloads/示例作者-试运行
~~~~

预计空间时不要只按视频条数计算。少量长视频也可能占用数 GB；不同作者差异很大，最好预留数倍空间。

### 第 2 步：打开项目目录

打开 Windows PowerShell，复制以下命令并按 Enter：

~~~~powershell
Set-Location "C:\Tools\jiji-douyin-downloader"
~~~~

确认当前目录：

~~~~powershell
Get-Location
~~~~

结果末尾应是 jiji-douyin-downloader。

### 第 3 步：编辑任务配置

打开现有配置：

~~~~powershell
notepad .\trial-task.yml
~~~~

至少核对以下字段：

- link：作者主页网址。
- path：专用输出目录，建议用 /，避免 YAML 中的反斜杠转义问题。
- number.post：首次设为 5，通过后可改为 10。
- thread：首次设为 1。
- filename_template：保持短文件名 {date}_{id}，避免 Windows 路径过长。
- folderstyle：保持 false。
- cookies：登录前应为 {}；不要手工粘贴 Cookie。

可直接使用下面的安全模板。把尖括号中的内容替换掉：

~~~~yaml
link:
  - "<作者主页网址>"

path: "D:/DouyinDownloads/<作者名>-试运行"
mode:
  - post

number:
  post: 5

thread: 1
retry_times: 2
rate_limit: 1
proxy: ""

database: true
database_path: "trial-task.db"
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

保存并关闭记事本。

为什么这样配置：

- number.post: 5：低风险试运行。
- thread: 1 和 rate_limit: 1：减小并发和请求频率，降低风控概率。
- database: true：记录已经处理过的视频，减少重复下载。
- folderstyle: false 与短文件名：解决 Windows MAX_PATH 导致的 .mp4.tmp 创建失败。
- 关闭音乐、封面、头像、JSON、评论、转写和通知：下载目录更干净，也避免额外网络服务。
- browser_fallback.enabled: false：不启用高风险浏览器回退。

每个任务最好使用不同的 database_path，例如 trial-task.db、trial-author-b.db。若复用同一个数据库，已记录的视频可能被跳过。

### 第 4 步：手动登录并获取临时 Cookie

运行：

~~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\login-douyin.ps1 -ConfigPath .\trial-task.yml
~~~~

接下来会发生：

1. 出现一个独立的 Microsoft Edge 窗口。
2. 你本人在 Edge 中完成抖音登录。密码、短信验证码等只输入到抖音页面，不要输入到终端或聊天。
3. 等主页明确显示已登录账号后，回到 PowerShell。
4. 在 PowerShell 中按一次 Enter。
5. 程序只报告保存了多少个 Cookie 字段，不打印字段值。

临时 Cookie 会保存在本机项目内：

- trial-task.yml 的 cookies 字段。
- .cookies.json。

这两个位置已经加入 Git 忽略规则，但仍应在下载完成后主动清除。

### 第 5 步：开始下载

先设置 UTF-8，避免中文标题触发 Windows GBK 编码错误：

~~~~powershell
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
~~~~

运行下载：

~~~~powershell
.\.venv\Scripts\python.exe .\run.py -c .\trial-task.yml --show-warnings
~~~~

运行期间不要频繁终止或重复启动。等待程序给出最终汇总。

首次在空输出目录试运行 5 条时，成功的最低标准：

- Total 为 5。
- Success 为 5。
- Failed 为 0。
- 输出目录出现 5 个非零大小的 .mp4 文件。

若启用了数据库并在同一目录做增量下载，已有作品可能显示为 Skipped。此时应满足 Failed=0、Success+Skipped=Total，并确认所有 Skipped 对应的本地 MP4 确实存在；最终 MP4 总数应达到目标数量。

若有失败，先看“故障排查”，不要立刻提高并发或连续重试。

### 第 6 步：只做预览，不删除

运行收尾工具但不带确认开关：

~~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\finalize-mp4.ps1 -ConfigPath .\trial-task.yml
~~~~

它会：

1. 从配置文件读取唯一的下载目录。
2. 拒绝盘符根、用户根、桌面、文档、下载、OneDrive 根、项目目录及链接目录。
3. 对每个 MP4 做快速基础可读性检查，并预测删除非 MP4 后会变空的全部目录。
4. 显示准备删除的非 MP4 文件和空目录。
5. 正常结束，不删除任何东西。

必须人工核对屏幕上的完整绝对路径。它应该是你刚才创建的专用下载目录。若不是，立即停止并修正 trial-task.yml 的 path。

### 第 7 步：深度验证并清理

确认预览路径正确后再运行：

~~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\finalize-mp4.ps1 -ConfigPath .\trial-task.yml -DeepValidation -ConfirmCleanup
~~~~

-DeepValidation 会让 ffmpeg 解码全部音视频帧，因此比快速检查慢，但能发现视频中段或尾部损坏。

只有所有 MP4 都通过验证后，工具才会：

- 删除下载目录内的 JSON、JSONL、临时文件、图片等所有非 MP4 文件。
- 删除空目录。
- 再次确认非 MP4 文件为 0、空目录为 0。

如果任意 MP4 校验失败，脚本会停止，且不会执行清理。先重新下载失败文件，再重新验证。

最终应看到类似：

~~~~text
ValidMp4Files             : 5
RemovedNonMp4Files        : 0
RemovedEmptyDirectories   : 0
RemainingNonMp4Files      : 0
RemainingEmptyDirectories : 0
~~~~

警告：带 -ConfirmCleanup 会永久删除配置指定目录内的所有非 MP4 文件。必须先执行无确认开关的预览；不要把其他资料混放进该专用目录。

### 第 8 步：清除本机 Cookie

运行：

~~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\clear-douyin-session.ps1 -ConfigPath .\trial-task.yml
~~~~

该工具会：

- 把配置中的 cookies 重置为 {}。
- 把 auto_cookie 设为 false。
- 删除项目根目录的 .cookies.json。
- 删除 config/cookies.json（如果存在）。
- 不打印 Cookie 值。

清理脚本会重新序列化 YAML，原有注释可能消失，但配置值会保留。它只清除本机文件，不等于撤销抖音服务器上的登录会话。如果使用的是临时或公共账号，还应在 Edge 中退出抖音，必要时到抖音账号安全设置中撤销设备会话。

验证本机 Cookie 已清除：

~~~~powershell
Test-Path .\.cookies.json
Select-String -Path .\trial-task.yml -Pattern "^cookies: \{\}$"
~~~~

第一条应返回 False；第二条应匹配到 cookies: {}。

### 第 9 步：最终人工抽查

从配置读取实际输出路径并打开，不要硬编码作者目录：

~~~~powershell
$DownloadRoot = .\.venv\Scripts\python.exe .\tools\config_output_root.py --config .\trial-task.yml
explorer $DownloadRoot
~~~~

人工完成以下检查：

- 随机播放至少 2 个视频的开头、中间和结尾。
- 声音与画面同步。
- 画面方向、分辨率正常。
- 检查是否仍带平台水印。
- 目录中只看到 .mp4，没有 .json、.jsonl、.tmp 或空文件夹。

程序能验证文件结构和解码，但“是否无水印”必须看画面确认。

## 四、从 5 条扩大到 10 条

只有当 5 条满足以下条件时再扩大：

- 成功数 5、失败数 0。
- 深度校验 5/5 通过。
- 手工播放正常。
- Cookie 已按流程清除。
- 磁盘空间充足。
- 没有频繁验证码、403、空响应或账号安全提醒。

然后把配置改为：

~~~~yaml
number:
  post: 10
thread: 1
rate_limit: 1
~~~~

由于第 8 步已经清除了 Cookie，不能直接再次下载。必须重新完整执行第 4～9 步：

1. 第 4 步重新由用户手动登录并获取临时 Cookie。
2. 第 5 步再次运行下载。
3. 第 6 步重新预览目标目录。
4. 第 7 步深度验证并清理。
5. 第 8 步再次清除 Cookie。
6. 第 9 步抽查新增视频。

复用原数据库和输出目录时，汇总常见为 Total=10、Success=5、Skipped=5、Failed=0，这是正常的增量结果。验收应看 Failed=0、Success+Skipped=Total，并确认最终目录有 10 个通过深度验证的 MP4；每个 Skipped 对应的本地文件必须仍然存在。

仍建议保持单线程。若长期稳定且确有需要，最多谨慎尝试 thread: 2，不要一开始就高并发。

## 五、另一台 Windows 电脑从零安装

### 1. 安装基础软件

安装：

- Git for Windows。
- Python 3.12（3.9～3.12 通常均可；安装时勾选 “Add Python to PATH”）。
- Microsoft Edge。
- 足够的本地磁盘空间。

不要从不明网站下载打包 EXE。

### 2. 克隆并固定已审计版本

在 PowerShell 中进入你准备放项目的目录，然后运行：

~~~~powershell
git clone https://github.com/jiji262/douyin-downloader.git
Set-Location .\douyin-downloader
git checkout bfd3caece067c789579590471e5316e25bd1c5b3
~~~~

固定提交是为了让教程与代码版本一致。项目为 MIT 许可证，但其调用的是非官方网页接口。

### 3. 创建隔离环境并安装依赖

~~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe -m playwright install chromium
~~~~

接收本教程配套包时，还需把以下文件复制到项目中的同名位置：

- login-douyin.ps1
- finalize-mp4.ps1
- clear-douyin-session.ps1
- tools/edge_cookie_fetcher.py
- tools/validate_mp4s.py
- tools/config_output_root.py
- tools/clear_douyin_session.py

并把安全模板保存为 trial-task.yml。建议文件名以 trial- 开头，并确认 .gitignore 至少包含：

~~~~gitignore
.cookies.json
config/cookies.json
config*.yml
config*.yaml
trial-*.yml
trial-*.yaml
*.local.yml
*.local.yaml
~~~~

如果没有收到配套登录脚本，可使用上游自带的手动登录工具：

~~~~powershell
.\.venv\Scripts\python.exe -m tools.cookie_fetcher --config .\trial-task.yml --output .\.cookies.json
~~~~

该命令会打开 Playwright Chromium。仍然必须由用户本人登录，不能让 Agent 自动填写密码或验证码。

随后按本教程“当前电脑快速执行”的下载、预览、深度验证和清理 Cookie 步骤操作，配置文件统一使用 trial-task.yml。

## 六、常见故障排查

| 现象 | 常见原因 | 处理方法 |
|---|---|---|
| Empty 200 response、反爬或获取用户信息失败 | Cookie 缺失、过期或登录后太快按 Enter | 重新运行登录脚本；确认主页已显示账号并等待几秒再按 Enter |
| 显示缺少 msToken、ttwid 等字段 | 登录页面请求尚未完整产生 Cookie | 重新登录，浏览主页片刻后再回终端确认 |
| UnicodeEncodeError: gbk | Windows 控制台编码问题 | 重新设置 PYTHONUTF8=1 和 PYTHONIOENCODING=utf-8 |
| [Errno 2] ... .mp4.tmp，路径中标题很长 | Windows 路径超长 | 保持 folderstyle: false 和 filename_template: "{date}_{id}"，缩短输出根目录 |
| No module named ... | 命令用了系统 Python，而非项目虚拟环境 | 始终用 .\.venv\Scripts\python.exe；重新安装 requirements |
| Edge 没有打开 | Edge 安装位置异常或 Playwright 未安装 | 确认 Edge 已安装；执行 pip install playwright；必要时改用上游 tools.cookie_fetcher |
| 元数据成功但下载失败 | 路径、磁盘、网络或 CDN 临时问题 | 检查剩余空间和输出路径；保持单线程，稍后只重试失败项 |
| 输出残留 JSON、JSONL、空目录 | 附件选项曾开启或旧文件残留 | 先运行收尾预览，再用 -DeepValidation -ConfirmCleanup |
| 收尾脚本拒绝目录 | 目录过于危险或包含 junction/符号链接 | 新建一个普通的专用子目录，并更新配置 path |
| 深度验证失败 | 文件中段或尾部损坏 | 不要清理；删除或隔离该失败 MP4，重新下载后再验证 |
| 再次运行时旧视频被跳过 | 数据库已记录该视频 | 为新任务换一个 database_path；不要随意删除仍需审计的数据库 |
| 清 Cookie 后仍保持网页登录 | 本地文件清理不等于服务器会话注销 | 在 Edge/抖音中手动退出，必要时撤销设备会话 |

## 七、批量下载的主要风险

- 账号风控：高频请求、并发过高或连续失败重试可能触发验证。
- Cookie 泄露：明文 Cookie 被发到聊天、日志、Git 或云同步目录，可能造成账号风险。
- 平台规则变化：网页接口、签名、CDN 地址随时可能变化。
- 磁盘占用：长视频数量少也可能占用数 GB。
- Windows 路径限制：作者名、标题、目录叠加后可能超过路径上限。
- 误删：收尾工具会删除专用输出目录中的所有非 MP4，因此必须先预览路径。
- 权利范围：作者授权的范围可能只覆盖下载，不一定覆盖二次发布、商业使用或修改。
- 水印/溯源：接口返回的文件不保证每次都无水印；去除或缺失水印也不代表版权授权自动扩大。

## 八、不要这样做

- 不要把 Cookie、二维码截图、短信验证码或账号密码发给 Agent。
- 不要用主账号或高权限账号做无必要的批量操作。
- 不要让 Selenium/Playwright 自动填写密码、短信验证码或绕过验证码。
- 不要开启高并发并持续重试。
- 不要下载私密、付费或受访问控制的素材。
- 不要启用第三方解析 API、通知、转写或上传服务，除非已单独审计并明确批准。
- 不要把输出目录设为桌面、下载、文档、OneDrive 根目录或项目目录。
- 不要跳过预览直接运行带 -ConfirmCleanup 的删除命令。
- 不要在 MP4 验证失败时执行清理。
- 不要把包含 Cookie 的 YAML 提交到 Git。

## 九、交付验收清单

任务完成时，执行者应报告以下内容，但不得报告 Cookie 值：

- 作者主页网址和授权范围已确认。
- 计划数量、成功数量、失败数量。
- MP4 数量、总字节数、总时长、分辨率/FPS。
- 深度校验模式以及 valid_count、invalid_count。
- 非 MP4 剩余数量为 0。
- 空目录剩余数量为 0。
- 最终输出目录的绝对路径。
- .cookies.json 不存在，配置为 cookies: {}。
- 人工抽查是否有水印、声画是否正常。
- 使用的项目提交：bfd3caece067c789579590471e5316e25bd1c5b3。

## 十、成功判定

只有同时满足以下条件才算完成：

1. 首次下载应 Success=Total 且 Failed=0；增量下载应 Failed=0、Success+Skipped=Total，且所有 Skipped 的本地文件存在。
2. 深度校验中 valid_count = MP4 数量 且 invalid_count = 0。
3. 收尾结果中 RemainingNonMp4Files = 0。
4. 收尾结果中 RemainingEmptyDirectories = 0。
5. 本机 Cookie 文件已删除，配置的 cookies 已清空。
6. 至少抽查 2 个视频的开头、中间、结尾，声画正常。
7. 人工确认水印情况符合授权和使用要求。