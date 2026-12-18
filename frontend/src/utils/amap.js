import AMapLoader from '@amap/amap-jsapi-loader'

let amapPromise = null

export function loadAMap() {
  const key = import.meta.env.VITE_AMAP_JS_KEY

  if (!key) {
    return Promise.reject(
      new Error('尚未配置高德地图 JS API Key')
    )
  }

  if (!amapPromise) {
    window._AMapSecurityConfig = {
      serviceHost:
        `${window.location.origin}/_AMapService`
    }

    amapPromise = AMapLoader.load({
      key,

      version: '2.0',

      plugins: [
        'AMap.Scale',

        'AMap.ToolBar',

        'AMap.Driving'
      ]
    }).catch(error => {
      amapPromise = null

      throw error
    })
  }

  return amapPromise
}


// 解析景点的经纬度
export function parseLocation(activity) {
  if (!activity) return null

  function valid(lng, lat) {
    return (
      Number.isFinite(lng) &&
      Number.isFinite(lat) &&
      lng >= -180 &&
      lng <= 180 &&
      lat >= -90 &&
      lat <= 90 &&
      !(lng === 0 && lat === 0)
    )
  }

  if (
    activity.longitude != null &&
    activity.latitude != null &&
    String(activity.longitude).trim() &&
    String(activity.latitude).trim()
  ) {
    const lng = Number(activity.longitude)

    const lat = Number(activity.latitude)

    if (valid(lng, lat)) {
      return [lng, lat]
    }
  }

  if (typeof activity.location === 'string') {
    const parts = activity.location.split(',')

    if (
      parts.length === 2 &&
      parts.every(item => item.trim())
    ) {
      const lng = Number(parts[0])

      const lat = Number(parts[1])

      if (valid(lng, lat)) {
        return [lng, lat]
      }
    }
  }

  if (
    Array.isArray(activity.location) &&
    activity.location.length === 2 &&
    activity.location.every(
      value => value != null && String(value).trim()
    )
  ) {
    const lng = Number(activity.location[0])

    const lat = Number(activity.location[1])

    if (valid(lng, lat)) {
      return [lng, lat]
    }
  }

  return null
}