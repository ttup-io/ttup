# ttup Cloudflare Workers 部署

将 ttup 文件上传服务部署到 Cloudflare Workers，使用 KV 存储文件。

## 前置要求

- Node.js 18+
- Cloudflare 账号
- Wrangler CLI

## 部署步骤

### 1. 安装依赖

```bash
cd cf
npm install
```

### 2. 登录 Cloudflare

```bash
npx wrangler login
```

### 3. 创建 KV 命名空间

```bash
npx wrangler kv:namespace create TTUP_KV
```

执行后会输出类似：
```
{ binding = "TTUP_KV", id = "xxxx..." }
```

### 4. 更新 wrangler.toml

将输出的 `id` 复制到 `wrangler.toml` 文件中：

```toml
[[kv_namespaces]]
binding = "TTUP_KV"
id = "your-kv-namespace-id"  # 替换为实际的 ID
```

### 5. 部署

```bash
npm run deploy
```

部署成功后会显示 Worker 的 URL，例如：
```
https://ttup.your-subdomain.workers.dev
```

## 本地开发

```bash
npm run dev
```

访问 `http://localhost:8787`

## 注意事项

### KV 存储限制

- **免费套餐**: 
  - 读取: 100,000 次/天
  - 写入: 1,000 次/天
  - 存储: 1GB
  
- **单值大小限制**: 25MB

### 文件存储

文件以 Base64 编码存储在 KV 中，适用于小文件。大文件建议使用 R2 存储。

### 自定义域名

1. 在 Cloudflare Dashboard 中添加自定义域名
2. 在 Workers 设置中绑定域名

```bash
npx wrangler domains add your-domain.com
```

## 命令

| 命令 | 说明 |
|------|------|
| `npm run dev` | 本地开发 |
| `npm run deploy` | 部署到 Cloudflare |
| `npm run tail` | 查看实时日志 |

## 配置

### 环境变量

在 Cloudflare Dashboard 或 `.dev.vars` 文件中配置：

```
ENVIRONMENT=production
```

### 调整限制

如果需要更大的存储或请求量，可以在 Cloudflare Dashboard 中升级套餐。
