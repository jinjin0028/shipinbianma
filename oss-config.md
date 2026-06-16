# 阿里云 OSS 配置信息

> 创建时间：2026-05-22
> 用途：视频中儿童行为研究 - 视频临时托管

---

## 📦 Bucket 信息

| 配置项 | 值 | 状态 |
|:---|:---|:---|
| **Bucket 名称** | `child-behavior-video` | ✅ 已创建 |
| **地域** | 华东1（杭州） | ✅ |
| **Endpoint** | `oss-cn-hangzhou.aliyuncs.com` | ✅ |
| **存储类型** | 标准存储 | ✅ |
| **读写权限** | 私有 | ✅ |

---

## 🔑 AccessKey

| 配置项 | 值 | 状态 |
|:---|:---|:---|
| `OSS_ACCESS_KEY_ID` | `从 .env 读取` | ✅ |
| `OSS_ACCESS_KEY_SECRET` | `从 .env 读取` | ✅ |

---

## 💰 费用预估

| 项目 | 单价 | 你的用量 | 月费用 |
|:---|:---|:---|:---|
| 标准存储 | ¥0.12/GB/月 | ~360 MB | **¥0.043** |
| 外网流量 | ¥0.50/GB | 极小 | ≈ ¥0 |
| 请求次数 | ¥0.01/万次 | 几十次 | ≈ ¥0 |

**总计：不到 5 分钱 / 月**

---

## .env 配置（已写入）

```bash
DASHSCOPE_API_KEY=从 .env 读取
OSS_ACCESS_KEY_ID=从 .env 读取
OSS_ACCESS_KEY_SECRET=从 .env 读取
OSS_ENDPOINT=oss-cn-hangzhou.aliyuncs.com
OSS_BUCKET_NAME=child-behavior-video
```

---

## 🔗 相关文件

- `.env` - 环境变量文件（⚠️ 勿提交 Git）
- `本地视频转URL.ipynb` - 视频上传脚本
- `url.md` - 生成的签名 URL 输出文件
