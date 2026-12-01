<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { TrendCharts } from '@element-plus/icons-vue'
import { init, use, type ECharts } from 'echarts/core'
import { LineChart } from 'echarts/charts'
import { GridComponent, LegendComponent, TooltipComponent, DataZoomComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

use([LineChart, GridComponent, LegendComponent, TooltipComponent, DataZoomComponent, CanvasRenderer])
const props = defineProps<{url?: string}>()
const labels = { machine: '机器', product: '产品名称', parameter: '参数' }
type Key = keyof typeof labels
type Choices = Record<Key, string[]>
type Line = { machine: string; product: string; parameter: string; item_no: string; unit: string; points: [string, string | number | null][] }
const choices = ref<Choices>()
const selected = ref<Choices>({ machine: [], product: [], parameter: [] })
const open = ref<Key | null>(null)
const localMinute = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })
const now = Date.now()
const start = ref(localMinute.format(now - 86400000).replace(' ', 'T'))
const end = ref(localMinute.format(now).replace(' ', 'T'))
const search = ref('')
const root = ref<HTMLElement>()
const busy = ref(false)
const error = ref('')
const groups = ref<{unit: string; lines: Line[]}[] | null>(null)
const ready = computed(() => Object.values(selected.value).every(values => values.length))
const charts: ECharts[] = []
const clock = new Intl.DateTimeFormat('zh-CN', { timeZone: 'Asia/Shanghai', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })
let observer: ResizeObserver | undefined
let request: AbortController | undefined

function dispose() { observer?.disconnect(); charts.splice(0).forEach(chart => chart.dispose()) }
function outside(event: Event) { if (!(event.target instanceof Element) || !event.target.closest('.compare-choice')) open.value = null }
function draw() {
  root.value?.querySelectorAll<HTMLElement>('.trend').forEach((element, index) => {
    const group = groups.value![index]!
    const chart = init(element)
    charts.push(chart)
    chart.setOption({ animation: false, color: ['#16746b','#bb5723','#3855a6','#a13d65','#726123','#2c7897'],
      legend: { type: 'scroll', top: 0, left: 6, right: 8 }, tooltip: { trigger: 'axis', renderMode: 'richText', confine: true },
      grid: { left: 60, right: 24, top: 56, bottom: 70 },
      xAxis: { type: 'time', axisLabel: { hideOverlap: true, formatter: (value: number) => clock.format(value) }, axisPointer: { label: { formatter: ({value}: {value:number}) => clock.format(value) } } },
      yAxis: { type: 'value', scale: true }, dataZoom: [{ type: 'slider', height: 18, bottom: 10, showDetail: false }],
      series: group.lines.map(line => ({ type: 'line', name: `${line.machine} · ${line.product} · ${line.parameter} [${line.item_no}]`,
        symbolSize: 6, showSymbol: true, data: line.points.map(([time, value]) => [Date.parse(time), value == null ? null : Number(value)]) })),
    })
    observer?.observe(element)
  })
}
async function load(optionsOnly = false) {
  if (busy.value || (!optionsOnly && !ready.value)) return
  if (!props.url) { error.value = '比较接口未配置。'; return }
  busy.value = true; error.value = ''; open.value = null
  const controller = new AbortController(); request = controller
  const timeout = setTimeout(() => controller.abort(), 30000)
  try {
    const query = new URLSearchParams(optionsOnly ? {options: '1'} : {start: start.value, end: end.value})
    if (!optionsOnly) for (const [key, values] of Object.entries(selected.value)) for (const value of values) query.append(key, value)
    const response = await fetch(`${props.url}?${query}`, { signal: controller.signal })
    if (response.redirected) throw new Error('请重新登录。')
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '读取失败。')
    if (request !== controller) return
    if (optionsOnly) choices.value = data as Choices
    else {
      const units = new Map<string, Line[]>()
      for (const line of data.series as Line[]) { if (!units.has(line.unit)) units.set(line.unit, []); units.get(line.unit)!.push(line) }
      dispose(); groups.value = [...units].map(([unit, lines]) => ({unit, lines})); await nextTick(); if (request === controller) draw()
    }
  } catch (reason) { if (request === controller) error.value = reason instanceof Error && !(reason instanceof SyntaxError) && !controller.signal.aborted ? reason.message : '查询未完成，请重试。' }
  finally { clearTimeout(timeout); busy.value = false }
}
onMounted(() => { document.addEventListener('click', outside); observer = new ResizeObserver(() => charts.forEach(chart => chart.resize())); void load(true) })
onBeforeUnmount(() => { document.removeEventListener('click', outside); request?.abort(); request = undefined; dispose() })
</script>

<template>
  <section ref="root" class="comparison">
    <header><h2><TrendCharts />参数比较</h2><small>北京时间</small></header>
    <form @submit.prevent="load()">
      <div v-for="(label,key) in labels" :key="key" class="compare-choice" @keydown.esc="open = null; ($event.currentTarget as HTMLElement).querySelector('button')?.focus()">
        <strong>{{ label }}</strong><button type="button" :aria-label="label + '多选'" :aria-expanded="open === key" :disabled="!choices" @click="open = open === key ? null : key; search = ''">{{ selected[key].length === 1 ? selected[key][0] : selected[key].length ? `已选 ${selected[key].length} 项` : `选择${label}` }} ▾</button>
        <div v-if="open === key && choices" class="options"><input v-model="search" type="search" :aria-label="`搜索${label}`" placeholder="搜索"><label v-for="value in choices[key].filter(value => value.toLowerCase().includes(search.trim().toLowerCase()))" :key="value"><input v-model="selected[key]" type="checkbox" :value="value">{{ value }}</label><small v-if="!choices[key].some(value => value.toLowerCase().includes(search.trim().toLowerCase()))">无匹配选项</small></div>
      </div>
      <label class="period"><strong>开始时间</strong><input v-model="start" type="datetime-local" required :max="end || undefined"></label>
      <label class="period"><strong>结束时间</strong><input v-model="end" type="datetime-local" required :min="start || undefined"></label>
      <button class="generate" :disabled="!ready || busy" type="submit"><TrendCharts />生成折线图</button>
    </form>
    <p v-if="error" role="alert">{{ error }} <button v-if="!choices" type="button" @click="load(true)">重试</button></p>
    <p v-if="busy" role="status">{{ choices ? '正在读取比较数据…' : '正在加载选项…' }}</p>
    <div v-if="groups?.length" class="plots"><section v-for="group in groups" :key="group.unit"><h3>实测值 · {{ group.unit || '无单位' }} <small>{{ group.lines.length }} 条曲线</small></h3><div class="trend" role="img" :aria-label="`${group.unit || '无单位'}实测值趋势`"></div></section></div>
    <p v-else-if="!busy && !error" class="placeholder" role="status">{{ groups ? '所选条件下没有巡检数据。' : '尚未生成比较图。' }}</p>
  </section>
</template>

<style scoped>
.comparison { background: white; padding: 18px 22px; color: #253e44; }.comparison header,.comparison h2,.generate { display: flex; align-items: center; gap: 8px; }.comparison header { justify-content: space-between; border-bottom: 2px solid #24756f; padding-bottom: 13px; }.comparison h2 { font-size: 21px; margin: 0; }.comparison svg { width: 20px; height: 20px; }.comparison small { font-size: 12px; color: #566d73; font-weight: normal; }
form { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)) minmax(120px,.7fr) auto; gap: 12px; align-items: end; padding: 16px 0; border-bottom: 1px solid #d9e4e2; }.compare-choice,.period { position: relative; display: grid; gap: 5px; min-width: 0; }strong { font-size: 12px; color: #526972; }button,select,input[type=search] { box-sizing: border-box; font: inherit; color: inherit; border: 1px solid #b9ccce; border-radius: 5px; background: #fbfdfc; padding: 7px 10px; min-width: 0; }button,select { cursor: pointer; }.compare-choice > button { text-align: left; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }.options { position: absolute; top: 100%; left: 0; z-index: 6; width: 100%; min-width: 0; max-height: 240px; overflow: auto; padding: 6px; background: white; border: 1px solid #b9ccce; box-shadow: 0 4px 14px #20383024; }.options input[type=search] { width: 100%; }.options label { display: flex; align-items: center; gap: 6px; padding: 6px 2px; overflow-wrap: anywhere; cursor: pointer; }.options input { accent-color: #216c64; }.generate { justify-content: center; background: #216c64; color: white; }.generate:disabled { opacity: .55; cursor: default; }.generate svg { width: 16px; height: 16px; }.comparison p { padding: 12px 0; }.comparison p[role=alert] { color: #a02c39; }.placeholder { color: #586c74; }.plots h3 { display: flex; justify-content: space-between; margin: 20px 0 10px; font-size: 15px; }.trend { height: 340px; width: 100%; min-width: 0; }
@media(max-width:900px){ form { grid-template-columns: repeat(2,minmax(0,1fr)); } }.comparison button:focus-visible { outline: 2px solid #24756f; }@media(max-width:560px){.comparison{padding:12px 8px}.trend{height:300px}form{gap:8px}.generate{grid-column:span 2}}
.period input { width: 100%; min-width: 0; box-sizing: border-box; padding: 7px 8px; border: 1px solid #b9ccce; border-radius: 5px; background: #fbfdfc; font: inherit; color: inherit; }
@media(min-width:1101px){form {grid-template-columns: repeat(3,minmax(0,1fr)) repeat(2,minmax(175px,1.2fr)) auto;}}
@media(min-width:901px) and (max-width:1100px){form {grid-template-columns: repeat(3,minmax(0,1fr));}}
@media(max-width:560px){.period {grid-column:span 2;}}
</style>