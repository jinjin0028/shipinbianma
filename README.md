# 儿童行为视频编码研究

基于千问视觉模型的亲子积木搭建视频时序编码项目。

## 版本管理（方案 A：推送自动打标签）

每次推送到 `main` 分支后，GitHub Actions 会自动：

1. 创建递增标签，格式：`vYYYY.MM.DD-001`（同一天多次推送则序号递增）
2. 创建对应的 GitHub Release，并写入提交说明

### 日常操作

```powershell
git add .
git commit -m "描述本次改动"
git push origin main
```

推送完成后，在 GitHub 仓库的 **Releases** 或 **Tags** 页面查看新版本。

### 回滚到指定稳定版本

```powershell
git fetch --tags
git tag -l "v2026.*"          # 列出标签
git checkout v2026.06.16-001  # 查看该版本代码（分离 HEAD）
```

若要让 `main` 分支回到某标签（谨慎操作）：

```powershell
git checkout main
git reset --hard v2026.06.16-001
git push --force origin main
```

### 不会上传到 GitHub 的内容

见 `.gitignore`：密钥、视频、切片图、CSV 结果、模型输出等保留在本地。

## 本地环境

1. 复制 `.env.example` 为 `.env` 并填写 API 密钥
2. 视频与 OSS 配置见 `oss-config.md`
3. 提示词版本：`任务完成质量编码提示词v2.0_*.md` / `v2.1_*.md`
