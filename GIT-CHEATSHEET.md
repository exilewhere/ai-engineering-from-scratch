# Git 速查表（对照你的实际踩坑）

> 这份是在 `02-git-and-collaboration` 一课之后，按你真实遇到的问题整理的。
> 位置：课程仓库根目录。本地可随时翻，不随课程更新。

---

## 1. 四层心智模型

```
工作目录        暂存区           本地仓库          远端仓库
(改文件)  --add-->  (待提交) --commit--> (历史) --push--> (GitHub)
                                          <--pull--
```

- **commit = 整个项目的快照**，可回退到任意一步 → 所以 `.venv`、模型权重绝不能被 commit
- **branch = 指向某个提交的指针**，创建几乎零成本 → 实验一律开分支
- **本地有仓库 ≠ 远端有**，`push` 才会同步过去

---

## 2. 每天只做三件事

| 动作 | 命令 |
|---|---|
| 经常存 | `git commit -m "说明"` |
| 推到远端 | `git push` |
| 实验开分支 | `git checkout -b <名字>` |

---

## 3. 六条肌肉记忆命令

```bash
git status                    # 永远第一步：我在哪、改了什么
git add <文件>                # 只加确认过的文件；不要 git add .
git commit -m "改了什么"      # 提交
git log --oneline -5          # 看历史，确认真的提交了
git checkout -b <分支名>      # 开分支
git push                      # 推远端（首次需 -u origin <分支>）
```

---

## 4. 每条命令的"成功信号"（最容易漏的检查）

| 命令 | 成功的样子 | 危险信号（其实是失败） |
|---|---|---|
| `git config --global x y` | **静默无输出** | 报 `invalid key` / `fatal` |
| `git init` | `Initialized empty Git repository` | `hint: Using 'master'` 只是提示，不是错 |
| `git add` | **静默** | `pathspec ... did not match` = 文件不存在或名字错 |
| `git commit` | `[分支 哈希] 说明` + `N files changed` | `nothing to commit` = **没有可提交内容，上一步没生效** |
| `git merge` | `Fast-forward` 或 `Merge made by` | `Already up to date` = **分支上没有新提交** |
| `git push` | `* [new branch]` / `Everything up-to-date` | `rejected` / `Permission denied` |
| `ssh -T git@github.com` | `Hi 用户名! You've successfully authenticated` | `Permission denied (publickey)` = 公钥没加 |

> 核心习惯：**每条命令执行完，问自己一句"这行输出说明成功了吗"，再决定下一步。**

---

## 5. 输入法事故清单（你踩过的全都在这）

| 你打的 | 应该 | 原因 |
|---|---|---|
| `print '...'` | `printf '...'` | 少了 `f` |
| `==graph` | `--graph` | 打了全角横线 `－` |
| `echo'def ... f"Bye"'"` | 必须有空格 + 直引号 | 全角弯引号 `"` `'` |
| `_pycache_/` | `__pycache__/` | 下划线被吞 |
| `new-optimizer'` | `new-optimizer` | 尾部多了一个引号 |

**固化规则：**
1. 敲命令前 **按 `Shift` 切英文**
2. 引号只用 `"` 和 `'`；看到弯引号立刻删
3. 词与词之间 **宁可多空格**

---

## 6. 多行粘贴 = 灾难（你的环境里）

以下写法**在你的终端里会粘贴成一行**，导致卡住或报错：

```bash
cat > file.py <<'PY'
def f():
    return 1
PY
```

**替代方案：**
- 一次只粘**一条单行命令**
- 写多行文件用 `nano 文件名` 手动敲
- 追加一行：`echo '内容' >> 文件`

---

## 7. .gitignore 必写条目

```
.venv/                    # Python 虚拟环境（几百 MB）
__pycache__/              # Python 缓存
*.pyc
.ipynb_checkpoints/
.pt  .pth  .safetensors   # 模型权重（几 GB）
.env  .env.*              # API 密钥，绝不能上传
DSH-PROGRESS.json         # 本地学习记录
node_modules/
```

**验证**：写完 `git status` 应该看不到这些东西。

---

## 8. .gitignore 的坑（你遇到过）

**即使写进 .gitignore，已经提交过的文件仍然会被继续跟踪。**
要用 `git rm --cached 文件名` 取消跟踪，再提交一次。

---

## 9. 分支流程（完整且不出错）

```bash
git checkout -b my-branch     # 1. 开分支
# ... 改文件 ...
cat 文件                      # 2. 验证真改了
git add 文件
git commit -m "说明"          # 3. 提交（必须有 [分支 哈希] 输出）
git checkout main             # 4. 回主干
git merge my-branch           # 5. 合并（必须有 Fast-forward 输出）
git log --oneline -3          # 6. 验证历史
```

---

## 10. 联网操作前先开代理

**你这里 `github.com:443` 直连会超时 134 秒。**

```bash
proxy_on          # 每次 fetch / pull / push / clone 之前
git push
```

---

## 11. 三个绝对不要

| 不要 | 原因 |
|---|---|
| ❌ `git add .` | 会把 `.venv`、大文件全加进去 |
| ❌ 在 GitHub 点 **Sync fork** | 会冲掉你的 `my-progress` 分支或制造冲突 |
| ❌ 往 `main` 推 | `main` 是你的 fork 原始内容，保持干净，改动走 `my-progress` |
| ❌ 以为要学 rebase / cherry-pick / submodule | 本课用不到，先把基础打稳 |

---

## 12. 一些常用的救命命令

```bash
git diff                      # 看未暂存的改动
git diff --staged             # 看已暂存的改动
git restore 文件              # 撤销工作区的修改
git restore --staged 文件     # 从暂存区撤回（不丢修改）
git log --oneline --graph --all   # 看分支图形（注意是两个短横）
git remote -v                 # 看远程地址
```

---

## 13. 你的具体配置（备份用）

```bash
git config --global user.name   # FHj
git config --global user.email  # fhj2007818@qq.com
git config --global init.defaultBranch  # main
# SSH: ~/.ssh/id_ed25519 (ed25519)
# 课程 fork: github.com/exilewhere/ai-engineering-from-scratch
#   工作分支: my-progress
```
