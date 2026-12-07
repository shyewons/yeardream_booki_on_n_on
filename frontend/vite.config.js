import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// 백엔드(FastAPI) 주소. 개발 서버(npm run dev)가 아래 주소로 온 요청을 백엔드로 넘겨 준다.
// 그래서 화면 코드에서는 fetch('/api/books') 처럼 주소 앞부분 없이 쓰면 된다 (CORS 설정도 필요 없다).
const BACKEND = 'http://127.0.0.1:8000'
const toBackend = ['/api', '/question', '/topics', '/validate', '/correct', '/suggest', '/log', '/health']

// https://vite.dev/config/
// 바깥 주소로 열 때 허용할 도메인 (2026-12-07). Vite 는 처음 보는 주소로 온 요청을 'Blocked request. This host is not allowed' 로 막는다.
//   .proxy.runpod.net: 런팟 HTTP 포트 주소, .ts.net: Tailscale Funnel, .trycloudflare.com: Cloudflare 임시 터널
//   npm run preview 도 server 의 설정(proxy · allowedHosts)을 그대로 쓴다
const ALLOWED_HOSTS = ['.proxy.runpod.net', '.ts.net', '.trycloudflare.com']

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: Object.fromEntries(toBackend.map((path) => [path, BACKEND])),
    allowedHosts: ALLOWED_HOSTS,
  },
})
