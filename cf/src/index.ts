import { Hono } from 'hono'
import { cors } from 'hono/cors'
import { serveStatic } from 'hono/cloudflare-workers'

type Bindings = {
  TTUP_KV: KVNamespace
  ENVIRONMENT: string
}

const app = new Hono<{ Bindings: Bindings }>()

// CORS middleware
app.use('/*', cors())

// Generate 8-char alphanumeric ID (lowercase + digits)
function generateFileId(): string {
  const chars = 'abcdefghijklmnopqrstuvwxyz0123456789'
  let result = ''
  for (let i = 0; i < 8; i++) {
    result += chars.charAt(Math.floor(Math.random() * chars.length))
  }
  return result
}

// Parse expires_in string to timestamp
function parseExpiresIn(expiresIn: string): number | null {
  if (!expiresIn) return null
  
  const match = expiresIn.match(/^(\d+)(s|m|h|d|w)$/)
  if (!match) return null
  
  const value = parseInt(match[1])
  const unit = match[2]
  
  const multipliers: Record<string, number> = {
    's': 1,
    'm': 60,
    'h': 3600,
    'd': 86400,
    'w': 604800
  }
  
  return Date.now() + value * multipliers[unit] * 1000
}

// Serve index.html
app.get('/', async (c) => {
  return c.html(getIndexHtml())
})

// Health check
app.get('/health', (c) => {
  return c.json({ status: 'ok' })
})

// Upload file
app.post('/upload', async (c) => {
  try {
    const formData = await c.req.formData()
    const file = formData.get('file') as File
    const expiresIn = formData.get('expires_in') as string | null
    const maxDownloads = formData.get('max_downloads') as string | null
    
    if (!file) {
      return c.json({ error: 'No file provided' }, 400)
    }
    
    const fileId = generateFileId()
    const ext = file.name.includes('.') ? '.' + file.name.split('.').pop() : '.bin'
    
    // Read file content
    const arrayBuffer = await file.arrayBuffer()
    
    // Store file in KV (base64 encoded)
    const fileData = btoa(String.fromCharCode(...new Uint8Array(arrayBuffer)))
    
    // Metadata
    const metadata = {
      filename: file.name,
      ext: ext,
      size: file.size,
      expiresAt: expiresIn ? parseExpiresIn(expiresIn) : null,
      maxDownloads: maxDownloads ? parseInt(maxDownloads) : null,
      downloadCount: 0,
      createdAt: Date.now()
    }
    
    // Store in KV
    await c.env.TTUP_KV.put(`file:${fileId}`, fileData, {
      expirationTtl: expiresIn ? Math.ceil(parseExpiresIn(expiresIn)! / 1000 - Date.now() / 1000) : undefined
    })
    await c.env.TTUP_KV.put(`meta:${fileId}`, JSON.stringify(metadata), {
      expirationTtl: expiresIn ? Math.ceil(parseExpiresIn(expiresIn)! / 1000 - Date.now() / 1000) : undefined
    })
    
    // Build URL
    const url = new URL(c.req.url)
    const downloadUrl = `${url.origin}/file/${fileId}`
    
    return c.json({
      file_id: fileId,
      filename: file.name,
      ext: ext,
      size: file.size,
      expires_at: metadata.expiresAt ? new Date(metadata.expiresAt).toISOString() : null,
      max_downloads: metadata.maxDownloads,
      url: downloadUrl
    })
  } catch (error) {
    console.error('Upload error:', error)
    return c.json({ error: 'Upload failed' }, 500)
  }
})

// Get file info
app.get('/info/:id', async (c) => {
  const fileId = c.req.param('id')
  
  const metaStr = await c.env.TTUP_KV.get(`meta:${fileId}`)
  if (!metaStr) {
    return c.json({ error: 'File not found' }, 404)
  }
  
  const meta = JSON.parse(metaStr)
  
  // Check expiration
  if (meta.expiresAt && Date.now() > meta.expiresAt) {
    await c.env.TTUP_KV.delete(`file:${fileId}`)
    await c.env.TTUP_KV.delete(`meta:${fileId}`)
    return c.json({ error: 'File expired' }, 410)
  }
  
  // Check download limit
  if (meta.maxDownloads !== null && meta.downloadCount >= meta.maxDownloads) {
    await c.env.TTUP_KV.delete(`file:${fileId}`)
    await c.env.TTUP_KV.delete(`meta:${fileId}`)
    return c.json({ error: 'Download limit reached' }, 410)
  }
  
  return c.json({
    file_id: fileId,
    filename: meta.filename,
    size: meta.size,
    ext: meta.ext,
    expires_at: meta.expiresAt ? new Date(meta.expiresAt).toISOString() : null,
    max_downloads: meta.maxDownloads,
    download_count: meta.downloadCount,
    created_at: new Date(meta.createdAt).toISOString()
  })
})

// Download file
app.get('/file/:id', async (c) => {
  const fileId = c.req.param('id')
  
  const [fileData, metaStr] = await Promise.all([
    c.env.TTUP_KV.get(`file:${fileId}`),
    c.env.TTUP_KV.get(`meta:${fileId}`)
  ])
  
  if (!fileData || !metaStr) {
    return c.json({ error: 'File not found' }, 404)
  }
  
  const meta = JSON.parse(metaStr)
  
  // Check expiration
  if (meta.expiresAt && Date.now() > meta.expiresAt) {
    await c.env.TTUP_KV.delete(`file:${fileId}`)
    await c.env.TTUP_KV.delete(`meta:${fileId}`)
    return c.json({ error: 'File expired' }, 410)
  }
  
  // Check download limit
  if (meta.maxDownloads !== null && meta.downloadCount >= meta.maxDownloads) {
    await c.env.TTUP_KV.delete(`file:${fileId}`)
    await c.env.TTUP_KV.delete(`meta:${fileId}`)
    return c.json({ error: 'Download limit reached' }, 410)
  }
  
  // Increment download count
  meta.downloadCount++
  await c.env.TTUP_KV.put(`meta:${fileId}`, JSON.stringify(meta))
  
  // If download limit reached after this download, delete file
  if (meta.maxDownloads !== null && meta.downloadCount >= meta.maxDownloads) {
    // Schedule deletion after response
    c.executionCtx.waitUntil(
      Promise.all([
        c.env.TTUP_KV.delete(`file:${fileId}`),
        c.env.TTUP_KV.delete(`meta:${fileId}`)
      ])
    )
  }
  
  // Decode base64 and return file
  const binaryString = atob(fileData)
  const bytes = new Uint8Array(binaryString.length)
  for (let i = 0; i < binaryString.length; i++) {
    bytes[i] = binaryString.charCodeAt(i)
  }
  
  return new Response(bytes, {
    headers: {
      'Content-Type': 'application/octet-stream',
      'Content-Disposition': `attachment; filename="${meta.filename}"`
    }
  })
})

// Delete file
app.delete('/file/:id', async (c) => {
  const fileId = c.req.param('id')
  
  const exists = await c.env.TTUP_KV.get(`file:${fileId}`)
  if (!exists) {
    return c.json({ error: 'File not found' }, 404)
  }
  
  await c.env.TTUP_KV.delete(`file:${fileId}`)
  await c.env.TTUP_KV.delete(`meta:${fileId}`)
  
  return c.json({ status: 'deleted', file_id: fileId })
})

// Index HTML
function getIndexHtml(): string {
  return `<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ttup - 文件上传</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; display: flex; justify-content: center; align-items: center; padding: 20px; }
        .container { background: white; border-radius: 20px; padding: 40px; max-width: 500px; width: 100%; box-shadow: 0 20px 60px rgba(0,0,0,0.3); }
        h1 { text-align: center; color: #333; margin-bottom: 30px; font-size: 2em; }
        .tabs { display: flex; margin-bottom: 30px; border-radius: 10px; overflow: hidden; background: #f5f5f5; }
        .tab { flex: 1; padding: 15px; text-align: center; cursor: pointer; border: none; background: transparent; font-size: 16px; transition: all 0.3s; }
        .tab.active { background: #667eea; color: white; }
        .panel { display: none; }
        .panel.active { display: block; }
        .drop-zone { border: 3px dashed #ddd; border-radius: 15px; padding: 40px; text-align: center; transition: all 0.3s; cursor: pointer; margin-bottom: 20px; }
        .drop-zone:hover, .drop-zone.drag-over { border-color: #667eea; background: #f8f9ff; }
        .drop-zone-icon { font-size: 48px; margin-bottom: 10px; }
        input[type="file"] { display: none; }
        .options { margin-bottom: 20px; }
        .option-group { margin-bottom: 15px; }
        .option-group label { display: block; margin-bottom: 5px; color: #666; font-size: 14px; }
        .option-group input { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 8px; font-size: 14px; }
        .btn { width: 100%; padding: 15px; border: none; border-radius: 10px; font-size: 16px; cursor: pointer; transition: all 0.3s; font-weight: 600; }
        .btn-primary { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; }
        .btn-primary:hover { transform: translateY(-2px); box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4); }
        .result { margin-top: 20px; padding: 20px; background: #f8f9ff; border-radius: 10px; display: none; }
        .result.show { display: block; }
        .result-url { background: white; padding: 15px; border-radius: 8px; margin-top: 10px; word-break: break-all; font-family: monospace; color: #667eea; }
        input[type="text"] { width: 100%; padding: 15px; border: 1px solid #ddd; border-radius: 10px; font-size: 16px; margin-bottom: 15px; }
        .error { color: #e74c3c; padding: 15px; background: #fdf2f2; border-radius: 10px; margin-top: 15px; display: none; }
        .error.show { display: block; }
        .loading { text-align: center; padding: 20px; display: none; }
        .loading.show { display: block; }
        .spinner { border: 3px solid #f3f3f3; border-top: 3px solid #667eea; border-radius: 50%; width: 30px; height: 30px; animation: spin 1s linear infinite; margin: 0 auto 10px; }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
        .file-info { background: #f8f9ff; padding: 15px; border-radius: 10px; margin-bottom: 15px; display: none; }
        .file-info.show { display: block; }
        .file-info p { margin: 5px 0; color: #666; }
    </style>
</head>
<body>
    <div class="container">
        <h1>📦 ttup</h1>
        <div class="tabs">
            <button class="tab active" data-tab="send">📤 发送</button>
            <button class="tab" data-tab="receive">📥 接收</button>
        </div>
        
        <div id="sendPanel" class="panel active">
            <div class="drop-zone" id="dropZone">
                <div class="drop-zone-icon">📁</div>
                <p>拖拽文件到这里或点击选择</p>
            </div>
            <input type="file" id="fileInput">
            <div class="options">
                <div class="option-group">
                    <label>过期时间 (如 1h, 24h, 7d)</label>
                    <input type="text" id="expiresIn" placeholder="可选">
                </div>
                <div class="option-group">
                    <label>最大下载次数</label>
                    <input type="number" id="maxDownloads" placeholder="可选" min="1">
                </div>
            </div>
            <button class="btn btn-primary" id="uploadBtn">上传文件</button>
            <div class="loading" id="loading">
                <div class="spinner"></div>
                <p>正在上传...</p>
            </div>
            <div class="result" id="uploadResult">
                <p>✅ 上传成功!</p>
                <div class="result-url" id="resultUrl"></div>
            </div>
            <div class="error" id="uploadError"></div>
        </div>
        
        <div id="receivePanel" class="panel">
            <input type="text" id="codeInput" placeholder="输入8位取件码" maxlength="8">
            <button class="btn btn-primary" id="downloadBtn">获取文件</button>
            <div class="loading" id="receiveLoading">
                <div class="spinner"></div>
                <p>正在获取...</p>
            </div>
            <div class="file-info" id="fileInfo"></div>
            <div class="error" id="receiveError"></div>
        </div>
    </div>
    
    <script>
        const tabs = document.querySelectorAll('.tab');
        const panels = document.querySelectorAll('.panel');
        const dropZone = document.getElementById('dropZone');
        const fileInput = document.getElementById('fileInput');
        const uploadBtn = document.getElementById('uploadBtn');
        const downloadBtn = document.getElementById('downloadBtn');
        
        let selectedFile = null;
        
        tabs.forEach(tab => {
            tab.addEventListener('click', () => {
                tabs.forEach(t => t.classList.remove('active'));
                panels.forEach(p => p.classList.remove('active'));
                tab.classList.add('active');
                document.getElementById(tab.dataset.tab + 'Panel').classList.add('active');
                document.getElementById('uploadError').classList.remove('show');
                document.getElementById('receiveError').classList.remove('show');
            });
        });
        
        dropZone.addEventListener('click', () => fileInput.click());
        
        dropZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            dropZone.classList.add('drag-over');
        });
        
        dropZone.addEventListener('dragleave', () => {
            dropZone.classList.remove('drag-over');
        });
        
        dropZone.addEventListener('drop', (e) => {
            e.preventDefault();
            dropZone.classList.remove('drag-over');
            selectedFile = e.dataTransfer.files[0];
            dropZone.innerHTML = '<div class="drop-zone-icon">📄</div><p>' + selectedFile.name + '</p>';
        });
        
        fileInput.addEventListener('change', (e) => {
            selectedFile = e.target.files[0];
            if (selectedFile) {
                dropZone.innerHTML = '<div class="drop-zone-icon">📄</div><p>' + selectedFile.name + '</p>';
            }
        });
        
        uploadBtn.addEventListener('click', async () => {
            if (!selectedFile) {
                showError('uploadError', '请选择文件');
                return;
            }
            
            const expiresIn = document.getElementById('expiresIn').value;
            const maxDownloads = document.getElementById('maxDownloads').value;
            
            const formData = new FormData();
            formData.append('file', selectedFile);
            if (expiresIn) formData.append('expires_in', expiresIn);
            if (maxDownloads) formData.append('max_downloads', maxDownloads);
            
            document.getElementById('loading').classList.add('show');
            document.getElementById('uploadResult').classList.remove('show');
            document.getElementById('uploadError').classList.remove('show');
            
            try {
                const response = await fetch('/upload', { method: 'POST', body: formData });
                const data = await response.json();
                
                if (response.ok) {
                    document.getElementById('resultUrl').textContent = data.url;
                    document.getElementById('uploadResult').classList.add('show');
                    dropZone.innerHTML = '<div class="drop-zone-icon">📁</div><p>拖拽文件到这里或点击选择</p>';
                    selectedFile = null;
                } else {
                    showError('uploadError', data.error || '上传失败');
                }
            } catch (err) {
                showError('uploadError', '网络错误，请重试');
            }
            
            document.getElementById('loading').classList.remove('show');
        });
        
        downloadBtn.addEventListener('click', async () => {
            const code = document.getElementById('codeInput').value.trim().toLowerCase();
            if (code.length !== 8) {
                showError('receiveError', '请输入8位取件码');
                return;
            }
            
            document.getElementById('receiveLoading').classList.add('show');
            document.getElementById('fileInfo').classList.remove('show');
            document.getElementById('receiveError').classList.remove('show');
            
            try {
                const response = await fetch('/info/' + code);
                
                if (!response.ok) {
                    const err = await response.json();
                    throw new Error(err.error || '文件不存在');
                }
                
                window.location.href = '/file/' + code;
            } catch (err) {
                showError('receiveError', err.message);
            }
            
            document.getElementById('receiveLoading').classList.remove('show');
        });
        
        function showError(id, msg) {
            const el = document.getElementById(id);
            el.textContent = msg;
            el.classList.add('show');
        }
    </script>
</body>
</html>`
}

export default app
