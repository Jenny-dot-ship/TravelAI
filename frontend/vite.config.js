import { defineConfig, loadEnv } from 'vite'

import vue from '@vitejs/plugin-vue'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')

  const securityCode = env.AMAP_JS_SECURITY_CODE

  function createAmapProxy(target) {
    return {
      target,

      changeOrigin: true,

      secure: true,

      rewrite(path) {
        const url = new URL(
          path,
          'http://localhost'
        )

        const pathname = url.pathname.replace(
          /^\/_AMapService/,
          ''
        )

        if (securityCode) {
          url.searchParams.set(
            'jscode',
            securityCode
          )
        }

        return `${pathname}?${url.searchParams.toString()}`
      },

      configure(proxy) {
        proxy.on('proxyReq', proxyReq => {
          proxyReq.removeHeader('authorization')
          proxyReq.removeHeader('cookie')
        })
      }
    }
  }

  return {
    plugins: [vue()],

    server: {
      host: '127.0.0.1',

      port: 5173,

      strictPort: true,

      proxy: {
        '/api': {
          target: 'http://127.0.0.1:8001',

          changeOrigin: true,

          timeout: 600000,

          proxyTimeout: 600000
        },

        '/_AMapService/v4/map/styles':
          createAmapProxy(
            'https://webapi.amap.com'
          ),

        '/_AMapService':
          createAmapProxy(
            'https://restapi.amap.com'
          )
      }
    }
  }
})