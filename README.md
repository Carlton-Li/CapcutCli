# CapcutCli

让 AI（或你自己）用命令行读取剪映草稿、修复字幕。只用 Python 标准库，不用安装别的包。

主要解决：剪掉气口后，字幕跟着被剪断，闪一下就消失。

## 现在有哪些能力

| 命令 | 作用 |
|---|---|
| `check` | 检查这台电脑能不能解密和加密草稿 |
| `inspect` | 查看草稿的时长、轨道、字幕数量、有空白的字幕数量 |
| `decrypt` | 把加密的草稿文件变成可读的 JSON |
| `encrypt` | 把 JSON 变回加密的草稿文件 |
| `export-srt` | 从草稿导出 SRT 字幕 |
| `fix-draft` | 复制草稿，在副本里补上被剪断的字幕，保留样式 |
| `fix-srt` | 补上 SRT 字幕之间的空白 |

还不能：合并被拆开的句子、剪视频、加素材、导出视频。

## 需要什么

- Windows
- 64 位 Python 3.10 或更新（只在 3.13 上测过）
- 剪映 **11.5** 的文件夹，里面要有 `videoeditor.dll`（`fix-srt` 不需要）

剪映可以用新版，但要留着 11.5 的文件夹。它默认在：

```text
%LOCALAPPDATA%\JianyingPro\Apps\11.5.0.14471
```

程序会自动找它。找不到时，用 `--jy "文件夹"` 或环境变量 `JY_DLL_DIR` 指定。

## 换一台电脑怎么用

本仓库不带剪映的 DLL：那是剪映公司的程序，不能转发。只放一个 DLL 多半也不够，它可能还要用到同文件夹里的其他文件。

| 功能 | 没有剪映 11.5 |
|---|---|
| `fix-srt` | 能用，装了 Python 就行 |
| 其他命令 | 处理加密草稿时不能用 |

步骤（只支持 Windows）：

1. 安装 64 位 Python，建议 3.13。
2. 下载剪映 11.5 的官方安装包：

   ```powershell
   winget download --id ByteDance.JianyingPro --exact --version 11.5.0.14471 --download-directory "D:\剪映11.5"
   ```

3. 安装 11.5。如果电脑上已有新版剪映，先别装：没测过会不会影响新版。
4. 下载本项目（私有仓库要先登录 GitHub）：

   ```powershell
   git clone https://github.com/Carlton-Li/CapcutCli.git C:\AI\CapcutCli
   ```

5. 检查：

   ```powershell
   py -3 C:\AI\CapcutCli\jy.py check
   ```

   看到 `"ok": true`，就说明加解密能用。

以上步骤还没在第二台电脑上实测。2026-12-03 查询时，winget 里还列着这个版本。

## 怎么调用

在其他项目里写完整路径就行：

```powershell
py -3 C:\AI\CapcutCli\jy.py check
py -3 C:\AI\CapcutCli\jy.py inspect "D:\草稿\我的视频"
py -3 C:\AI\CapcutCli\jy.py export-srt "D:\草稿\我的视频" "D:\字幕.srt"
py -3 C:\AI\CapcutCli\jy.py decrypt "D:\草稿\我的视频" "D:\明文.json"
py -3 C:\AI\CapcutCli\jy.py encrypt "D:\明文.json" "D:\draft_content.json"
py -3 C:\AI\CapcutCli\jy.py fix-srt "D:\字幕.srt" "D:\字幕_修复.srt" --gap 1.5 --tail 0.3
```

`fix-srt`：间隔不超过 `--gap` 秒就补满，超过就只延长 `--tail` 秒。

### 修复草稿里的字幕

1. 在剪映里保存，然后完全退出。
2. 先看会改多少，不写任何文件：

   ```powershell
   py -3 C:\AI\CapcutCli\jy.py fix-draft "D:\草稿\我的视频" "D:\草稿\我的视频_修复" --dry-run
   ```

3. 去掉 `--dry-run`，生成副本。
4. 打开剪映，检查副本。

副本要放在剪映的草稿文件夹里，才会出现在剪映首页。

### 返回结果

每条命令都输出 JSON。成功时 `"ok": true`，退出码 0；失败时 `"ok": false` 并写明 `error`，退出码 1。
（参数写错时，只显示用法说明，退出码 2。）

## 给 AI 的使用规则

1. 先运行 `check`，再运行 `inspect`。
2. 修改前，让用户保存并退出剪映，再备份草稿。
3. 先用 `--dry-run`，把数量告诉用户。
4. 只改副本，不改原草稿。`--allow-running` 只用于读备份，不要用来绕过“剪映正在运行”的提醒。
5. 让用户在剪映里确认副本，再算完成。

## 修复规则

- 字幕的显示时长比逐字时间短 0.1 秒以上，算被剪断：补到逐字时间的结尾，但不越过下一条。
- 处理后剩下的空白不超过 0.5 秒：补满。
- 只处理识别出的字幕，不动标题文字。文字、样式、开始时间都不变。
- 只修主时间线。

## 测试情况（2026-12-03）

- 用剪映 11.8 保存的真实草稿测试：998 条字幕，延长 456 条；有空白的从 460 条减到 4 条。
- 生成的副本已由用户在剪映里确认可用。
- 剪映 11.8 和 12.0 自带的解密返回空内容，所以必须用 11.5。

运行测试：

```powershell
py -3 -m unittest discover -s tests
```

## 注意

- 这不是剪映官方工具，可能违反剪映的用户协议。只处理你自己的草稿。
- 剪映更新后，可能失效。
- 本仓库不包含剪映的程序或 DLL，也不包含任何草稿。

## 来源

- 草稿加解密的调用方法参考了 [jy-draftc](https://github.com/wenshui330/jy-draftc)（MIT），用 Python 重写。许可见 [THIRD_PARTY.md](THIRD_PARTY.md)。
- 字幕修复是自己写的。
- 没有使用 [capcut-cli](https://github.com/renezander030/capcut-cli) 的代码。
