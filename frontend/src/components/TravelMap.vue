<script setup>
import {
  ref,
  computed,
  watch,
  onMounted,
  onBeforeUnmount
} from 'vue'

import {
  Location,
  Refresh,
  Guide
} from '@element-plus/icons-vue'

import {
  loadAMap,
  parseLocation
} from '../utils/amap'

const props = defineProps({
  day: {
    type: Object,
    required: true
  }
})

const emit = defineEmits(['select'])

const mapContainer = ref(null)

const loading = ref(false)

const errorMessage = ref('')

const routeMessage = ref('')

const selectedIndex = ref(-1)

const routeLoading = ref(false)

let AMap = null

let map = null

let markers = []

let lines = []

let observer = null

let renderVersion = 0

let destroyed = false

const routeCache = new Map()

const points = computed(() => {
  return (props.day.activities || [])
    .map((item, index) => ({
      index,

      name: item.name,

      address: item.address,

      position: parseLocation(item),

      start_time: item.start_time,

      end_time: item.end_time
    }))
    .filter(item => item.position)
})

const missingCount = computed(() => {
  return (
    (props.day.activities || []).length -
    points.value.length
  )
})

function clearOverlays() {
  if (!map) return

  if (markers.length) {
    map.remove(
      markers.map(item => item.marker)
    )
  }

  if (lines.length) {
    map.remove(lines)
  }

  markers = []

  lines = []
}

function createMarkerContent(number, active = false) {
  const element = document.createElement('div')

  element.textContent = String(number)

  Object.assign(element.style, {
    width: '34px',

    height: '34px',

    lineHeight: '30px',

    borderRadius: '50%',

    background: active ? '#ed9846' : '#087f73',

    border: '2px solid white',

    color: 'white',

    textAlign: 'center',

    fontWeight: 'bold',

    fontSize: '15px',

    boxShadow: '0 4px 12px rgba(0,0,0,0.23)',

    cursor: 'pointer',

    transform: active ? 'scale(1.2)' : 'scale(1)'
  })

  return element
}

function focusActivity(index, notify = true) {
  if (!map) return

  const target = markers.find(
    item => item.index === index
  )

  if (!target) return

  selectedIndex.value = index

  for (const item of markers) {
    item.marker.setContent(
      createMarkerContent(
        item.index + 1,
        item.index === index
      )
    )
  }

  map.setZoomAndCenter(
    15,
    target.position
  )

  if (notify) {
    emit('select', index)
  }
}

function fitAll() {
  if (!map || !markers.length) return

  if (markers.length === 1) {
    map.setZoomAndCenter(
      14,
      markers[0].position
    )

    return
  }

  map.setFitView(
    [
      ...markers.map(item => item.marker),
      ...lines
    ],

    false,

    [60, 60, 60, 60],

    16
  )
}

function drawLine(path, fallback = false) {
  if (!map || path.length < 2) return

  const line = new AMap.Polyline({
    path,

    strokeColor: fallback
      ? '#e6a23c'
      : '#087f73',

    strokeWeight: fallback ? 4 : 6,

    strokeOpacity: 0.85,

    strokeStyle: fallback
      ? 'dashed'
      : 'solid',

    showDir: !fallback,

    lineJoin: 'round',

    lineCap: 'round'
  })

  map.add(line)

  lines.push(line)
}

function searchDriving(start, end) {
  const cacheKey = `${start.join(',')}-${end.join(',')}`

  if (routeCache.has(cacheKey)) {
    return Promise.resolve(
      routeCache.get(cacheKey)
    )
  }

  return new Promise((resolve, reject) => {
    const driving = new AMap.Driving()

    let settled = false

    const timer = setTimeout(() => {
      settled = true

      reject(new Error('路线查询超时'))
    }, 15000)

    driving.search(
      new AMap.LngLat(start[0], start[1]),

      new AMap.LngLat(end[0], end[1]),

      (status, result) => {
        if (settled) return

        settled = true

        clearTimeout(timer)

        if (
          status !== 'complete' ||
          !result?.routes?.length
        ) {
          reject(new Error('未查询到驾车路线'))

          return
        }

        const route = result.routes[0]

        const path = (route.steps || [])
          .flatMap(step => step.path || [])

        if (path.length < 2) {
          reject(new Error('驾车路线缺少坐标'))

          return
        }

        const data = {
          path,

          distance: Number(route.distance || 0),

          time: Number(route.time || 0)
        }

        routeCache.set(cacheKey, data)

        resolve(data)
      }
    )
  })
}

async function renderDay() {
  if (!map || !AMap) return

  const version = ++renderVersion

  clearOverlays()

  selectedIndex.value = -1

  routeMessage.value = ''

  routeLoading.value = false

  const currentPoints = points.value

  if (!currentPoints.length) {
    routeMessage.value =
      '当天景点缺少有效坐标，暂时无法绘制地图'

    return
  }

  for (const point of currentPoints) {
    const marker = new AMap.Marker({
      position: point.position,

      title: point.name,

      content: createMarkerContent(
        point.index + 1
      ),

      offset: new AMap.Pixel(-17, -17),

      zIndex: 120
    })

    marker.on('click', () => {
      focusActivity(point.index)
    })

    map.add(marker)

    markers.push({
      marker,

      index: point.index,

      position: point.position
    })
  }

  fitAll()

  if (currentPoints.length === 1) {
    routeMessage.value = '当天仅有一个可定位景点'

    return
  }

  routeLoading.value = true

  let distance = 0

  let seconds = 0

  let success = 0

  let fallback = 0

  for (let i = 0; i < currentPoints.length - 1; i++) {
    const from = currentPoints[i]

    const to = currentPoints[i + 1]

    // 避免跨过缺少坐标的中间景点
    if (to.index !== from.index + 1) {
      continue
    }

    try {
      const route = await searchDriving(
        from.position,
        to.position
      )

      if (
        version !== renderVersion ||
        destroyed
      ) {
        return
      }

      drawLine(route.path)

      distance += route.distance

      seconds += route.time

      success++
    } catch {
      if (
        version !== renderVersion ||
        destroyed
      ) {
        return
      }

      drawLine(
        [from.position, to.position],
        true
      )

      fallback++
    }
  }

  if (version !== renderVersion || destroyed) {
    return
  }

  routeLoading.value = false

  const messages = []

  if (success > 0) {
    messages.push(
      `已查询${success}段驾车路线，约` +
      `${(distance / 1000).toFixed(1)}公里，` +
      `${Math.ceil(seconds / 60)}分钟`
    )
  }

  if (fallback > 0) {
    messages.push(
      `${fallback}段路线查询失败，橙色虚线仅表示景点连线`
    )
  }

  routeMessage.value =
    messages.join('；') || '没有可连续查询的路线'

  fitAll()
}

async function initMap() {
  if (loading.value) return

  loading.value = true

  errorMessage.value = ''

  try {
    AMap = await loadAMap()

    if (destroyed || !mapContainer.value) {
      return
    }

    if (map) {
      map.destroy()
    }

    map = new AMap.Map(mapContainer.value, {
      zoom: 12,

      viewMode: '2D',

      resizeEnable: true
    })

    map.addControl(
      new AMap.Scale()
    )

    map.addControl(
      new AMap.ToolBar({
        position: 'RT'
      })
    )

    observer?.disconnect()

    observer = new ResizeObserver(() => {
      map?.resize()
    })

    observer.observe(mapContainer.value)

    await renderDay()
  } catch (error) {
    console.error('地图加载失败', error)

    errorMessage.value =
      '地图加载失败，请检查高德地图 Key、安全密钥及网络配置'
  } finally {
    loading.value = false
  }
}

watch(
  () => props.day,

  () => {
    renderDay()
  },

  {
    deep: true
  }
)

onMounted(() => {
  initMap()
})

onBeforeUnmount(() => {
  destroyed = true

  renderVersion++

  observer?.disconnect()

  clearOverlays()

  map?.destroy()

  map = null

  routeCache.clear()
})

defineExpose({
  focusActivity,

  fitAll
})
</script>

<template>
  <section class="map-section">

    <div class="map-header">

      <div>

        <strong>
          <el-icon><Guide /></el-icon>

          第{{ day.day }}天旅行路线
        </strong>

        <p>
          {{ day.theme }}
        </p>

      </div>

      <el-button
        :icon="Refresh"
        @click="fitAll"
      >
        查看全程
      </el-button>

    </div>

    <el-alert
      v-if="errorMessage"
      type="warning"
      :title="errorMessage"
      :closable="false"
      show-icon
    />

    <el-button
      v-if="errorMessage"
      type="primary"
      plain
      @click="initMap"
    >
      重新加载地图
    </el-button>

    <div
      v-show="!errorMessage"
      ref="mapContainer"
      v-loading="loading"
      class="map-container"
    ></div>

    <div class="map-info">

      <span v-if="routeLoading">
        正在查询真实驾车路线……
      </span>

      <span v-else>
        {{ routeMessage }}
      </span>

      <span v-if="missingCount > 0">
        {{ missingCount }}个景点缺少坐标
      </span>

    </div>

    <div class="point-list">

      <button
        v-for="point in points"
        :key="point.index"
        :class="{
          active: selectedIndex === point.index
        }"
        @click="focusActivity(point.index)"
      >
        <span>{{ point.index + 1 }}</span>

        {{ point.name }}
      </button>

    </div>

    <div class="map-note">

      <el-icon><Location /></el-icon>

      绿色实线为高德驾车参考路线，橙色虚线为景点示意连线。

    </div>

  </section>
</template>

<style scoped>
.map-section {
  margin: 20px 0 30px;

  border: 1px solid #e1ebeb;

  border-radius: 16px;

  padding: 18px;
}

.map-header {
  display: flex;

  align-items: center;

  justify-content: space-between;

  margin-bottom: 16px;

  gap: 12px;
}

.map-header strong {
  font-size: 17px;
}

.map-header p {
  margin: 8px 0 0;

  font-size: 13px;

  color: #71818c;
}

.map-container {
  width: 100%;

  height: 430px;

  background: #edf3f3;

  border-radius: 12px;

  overflow: hidden;
}

.map-info {
  display: flex;

  flex-wrap: wrap;

  gap: 15px;

  margin-top: 16px;

  color: #087f73;

  font-size: 14px;

  line-height: 1.8;
}

.point-list {
  display: flex;

  flex-wrap: wrap;

  gap: 10px;

  margin: 16px 0;
}

.point-list button {
  display: flex;

  align-items: center;

  gap: 8px;

  padding: 8px 14px;

  border-radius: 22px;

  border: 1px solid #deebea;

  background: white;

  cursor: pointer;

  color: #35565a;
}

.point-list button.active {
  background: #e9f7f4;

  border-color: #087f73;

  color: #087f73;
}

.point-list button span {
  display: inline-flex;

  align-items: center;

  justify-content: center;

  width: 22px;

  height: 22px;

  color: white;

  background: #087f73;

  border-radius: 50%;
}

.map-note {
  font-size: 12px;

  color: #84949d;

  line-height: 1.8;
}

@media (max-width: 768px) {
  .map-container {
    height: 320px;
  }

  .map-section {
    padding: 12px;
  }
}
</style>