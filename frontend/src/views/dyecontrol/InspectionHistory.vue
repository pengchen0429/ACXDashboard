<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { ArrowRight, ArrowLeft, Clock, Search, Tickets } from '@element-plus/icons-vue'

const props = defineProps({ url: String })
const start = ref('')
const end = ref('')
const labels = { machine: '机台', batch_no: '批次号' }
type Choices = Record<keyof typeof labels, string[]>
type Filters = Choices & { start: string; end: string }
const draft = ref<Choices>({ machine: [], batch_no: [] })
const options = ref<Choices>()
const form = ref<HTMLFormElement>()

function closeMenus(event?: Event) {
  form.value?.querySelectorAll('details[open]').forEach(menu => {
    if (!event || !(event.target instanceof Node) || !menu.contains(event.target)) menu.removeAttribute('open')
  })
}
type InspectionRecord = { id: number | string } & Partial<Record<keyof typeof columns, string | number | null>>
type Summary = { id: string; collect_time: string; machine: string; status: string | null }
const result = ref<{ page: number; filters: Filters; records: Summary[]; hasNext: boolean } | null>(null)
const selected = ref('')
const details = ref<InspectionRecord[]>([])
const detailBusy = ref(false)
const detailError = ref(false)
let detailRequest: AbortController | undefined
const busy = ref(false)
const error = ref('')
let controller: AbortController | undefined

const columns = {
  collect_time: '采集时间', batch_no: '批次号', product_name: '产品名称',
  item_name: '参数名称', actual_value: '实测值', control_type: '控制类型',
}

async function fetchPage(page: number, savedFilters?: Filters) {
  if (busy.value || !props.url) return
  closeMenus()
  const filters = savedFilters ?? { start: start.value, end: end.value, machine: [...draft.value.machine], batch_no: [...draft.value.batch_no] }
  if (filters.start && filters.end && filters.start > filters.end) {
    error.value = '请选择有效的采集时间范围。'
    return
  }
  closeDetails()
  busy.value = true
  error.value = ''
  controller = new AbortController()
  const request = controller
  const timeout = setTimeout(() => request.abort(), 20000)
  try {
    const query = new URLSearchParams({ page: String(page) })
    if (filters.start) query.set('start', filters.start)
    if (filters.end) query.set('end', filters.end)
    if (!options.value) query.set('options', '1')
    for (const value of filters.machine) query.append('machine', value)
    for (const value of filters.batch_no) query.append('batch_no', value)
    const response = await fetch(`${props.url}?${query}`, { signal: request.signal })
    if (!response.ok || response.redirected) throw new Error('Inspection request failed')
    const data: { records: Summary[]; has_next: boolean; options?: Choices } = await response.json()
    if (data.options) options.value = data.options
    result.value = { page, filters, records: data.records, hasNext: data.has_next }
  } catch {
    error.value = '巡检记录查询失败，请重试。'
  } finally {
    clearTimeout(timeout)
    busy.value = false
  }
}

function closeDetails() {
  detailRequest?.abort()
  detailRequest = undefined
  selected.value = ''
  details.value = []
  detailBusy.value = false
  detailError.value = false
}

async function toggleDetails(id: string) {
  const collapse = selected.value === id && !detailError.value
  closeDetails()
  if (collapse || busy.value || !props.url) return
  selected.value = id
  detailBusy.value = true
  const request = new AbortController()
  detailRequest = request
  const timeout = setTimeout(() => request.abort(), 20000)
  try {
    const response = await fetch(`${props.url}?${new URLSearchParams({ record_id: id })}`, { signal: request.signal })
    if (!response.ok || response.redirected) throw new Error('Inspection detail request failed')
    const data: { records: InspectionRecord[] } = await response.json()
    if (detailRequest === request) details.value = data.records
  } catch {
    if (detailRequest === request) detailError.value = true
  } finally {
    clearTimeout(timeout)
    if (detailRequest === request) detailBusy.value = false
  }
}

onMounted(() => {
  document.addEventListener('click', closeMenus)
  void fetchPage(1)
})
onBeforeUnmount(() => { document.removeEventListener('click', closeMenus); controller?.abort(); closeDetails() })
</script>

<template>
  <section class="journal" aria-label="历史巡检记录">
  <header class="journal-head"><div class="journal-title"><span class="title-icon"><Tickets /></span><h2>历史巡检记录</h2></div><span class="zone"><Clock />北京时间</span></header>
  <form ref="form" class="tool inspection-filters" @submit.prevent="fetchPage(1)">
    <label>开始时间<input v-model="start" class="inp" type="datetime-local"></label>
    <label>结束时间<input v-model="end" class="inp" type="datetime-local"></label>
    <div v-for="(label, key) in labels" :key="key" class="choice-field"><span>{{ label }}</span>
    <details class="choice" @keydown.esc="($event.currentTarget as HTMLDetailsElement).querySelector('summary')?.focus(); closeMenus()">
      <summary class="inp" :aria-label="label + '筛选'">{{ draft[key].length ? `已选 ${draft[key].length} 项` : `全部${label}` }}</summary>
      <div class="choice-menu">
        <label v-for="value in options?.[key]" :key="value"><input v-model="draft[key]" type="checkbox" :value="value">{{ value }}</label>
        <span v-if="!options?.[key].length">{{ busy ? '加载中…' : '暂无选项' }}</span>
      </div>
    </details></div>
    <button class="btn query" type="submit" :disabled="busy || !props.url"><Search />{{ busy ? '查询中…' : '查询' }}</button>
  </form>
  <div v-if="error" class="empty down" role="alert">{{ error }}</div>
  <div v-if="busy && !result" class="empty" role="status">正在读取历史巡检记录…</div>
  <template v-if="result">
    <div class="list-head"><h3>巡检列表</h3><span>本页 {{ result.records.length }} 条</span></div>
    <div v-if="result.records.length" class="tbl-wrap inspection-table" tabindex="0" aria-label="历史巡检记录">
      <table class="tbl inspection-summary">
        <thead><tr><th scope="col">采集时间</th><th scope="col">机台号</th><th scope="col">状态</th></tr></thead>
        <tbody>
          <template v-for="record in result.records" :key="record.id">
            <tr class="summary-row" :class="{ opened: selected === record.id }" @click="toggleDetails(record.id)">
              <td><button type="button" class="expand" :disabled="busy" :aria-expanded="selected === record.id" @click.stop="toggleDetails(record.id)"><ArrowRight aria-hidden="true" /><time :datetime="record.collect_time"><strong>{{ record.collect_time.slice(11, 19) }}</strong><small>{{ record.collect_time.slice(0, 10) }}</small></time></button></td>
              <td><span class="machine-code">{{ record.machine }}</span></td><td><span class="record-status" :class="{ pending: !record.status }">{{ record.status || '未判定' }}</span></td>
            </tr>
            <tr v-if="selected === record.id" class="detail-row"><td colspan="3">
              <div class="detail-head"><strong>点位明细</strong><span v-if="!detailBusy && !detailError">{{ details.length }} 个点位</span></div>
              <div v-if="detailBusy" role="status">正在读取明细…</div>
              <div v-else-if="detailError" role="alert">明细读取失败。<button class="mini" @click="toggleDetails(record.id)">重试</button></div>
              <div v-else-if="!details.length">没有对应的点位明细。</div>
              <div v-else class="tbl-wrap" tabindex="0" aria-label="点位明细"><table class="tbl">
                <thead><tr><th v-for="(label, key) in columns" :key="key" scope="col">{{ label }}</th></tr></thead>
                <tbody><tr v-for="point in details" :key="point.id"><td v-for="(_, key) in columns" :key="key" :class="{ reading: key === 'actual_value' }">{{ key === 'collect_time' ? record.collect_time.replace('T', ' ') : (point[key] ?? '—') }}</td></tr></tbody>
              </table></div>
            </td></tr>
          </template>
        </tbody>
      </table>
    </div>
    <div v-else-if="!busy && !error" class="empty" role="status">没有匹配的巡检记录。</div>
    <div class="pager">
      <span>第 {{ result.page }} 页</span>
      <button class="mini" aria-label="上一页" title="上一页" :disabled="busy || result.page === 1" @click="fetchPage(result.page - 1, result.filters)"><ArrowLeft /></button>
      <button class="mini" aria-label="下一页" title="下一页" :disabled="busy || !result.hasNext" @click="fetchPage(result.page + 1, result.filters)"><ArrowRight /></button>
    </div>
  </template>
  </section>
</template>

<style scoped>
.journal { background: white; padding: 16px 22px; color: #233644; font-variant-numeric: tabular-nums; }
.journal svg { display: inline-block; width: 16px; height: 16px; flex: none; }
.journal-head,.journal-title,.list-head,.zone,.detail-head { display: flex; align-items: center; gap: 10px; }
.journal-head { justify-content: space-between; padding: 0 0 15px; border-bottom: 2px solid #24756f; }
.journal h2,.journal h3 { margin: 0; color: #213b42; }
.journal h2 { font-size: 21px; }.journal h3 { font-size: 16px; }
.title-icon { display: grid; place-items: center; width: 34px; height: 34px; border-radius: 6px; background: #e1efeb; color: #22665f; }.title-icon svg { width: 21px; height: 21px; }
.zone,.list-head span,.detail-head span { font-size: 12px; color: #576b73; }.zone { gap: 5px; }
#dyecontrol-app .inspection-filters { display: grid; grid-template-columns: repeat(2,minmax(160px,1.3fr)) repeat(2,minmax(110px,1fr)) auto; align-items: end; gap: 12px; padding: 16px 0; background: white; }
.choice-field,.inspection-filters > label { display: grid; gap: 5px; min-width: 0; font-size: 12px; font-weight: 600; color: #536870; }
#dyecontrol-app .inspection-filters .inp { box-sizing: border-box; width: 100%; min-width: 0; height: 36px; padding: 7px 10px; border: 1px solid #bdcdd1; border-radius: 5px; background: #fbfcfc; color: #273f47; }
#dyecontrol-app .inspection-filters .query { display: inline-flex; align-items: center; justify-content: center; gap: 7px; height: 36px; padding: 0 18px; background: #216c64; border-color: #216c64; color: white; }
.list-head { justify-content: space-between; margin: 20px 0 9px; }
.inspection-filters label { display: grid; gap: 4px; min-width: 0; max-width: 100%; font-size: 12px; }
.inspection-filters input { max-width: 100%; }
.choice { position: relative; min-width: 0; }
.choice summary { cursor: pointer; }
.choice-menu { position: absolute; z-index: 5; min-width: 100%; width: max-content; max-width: min(19rem, 85vw); max-height: 16rem; overflow: auto; padding: 6px; border: 1px solid var(--line); background: var(--panel, white); box-shadow: 0 4px 12px #0002; }
.choice-menu label { display: flex; align-items: center; gap: 8px; padding: 5px; cursor: pointer; overflow-wrap: anywhere; }
.choice-menu { border-radius: 5px; }.choice-menu label:hover { background: #edf5f3; }.choice-menu input { accent-color: #216c64; }
.inspection-table { margin-top: 10px; background: var(--panel); }
#dyecontrol-app table.inspection-summary { min-width: 0; table-layout: fixed; }
.inspection-summary > thead > tr > th:first-child { width: 48%; }
#dyecontrol-app .inspection-summary > thead th { background: #eaf0f0; padding: 9px 14px; color: #435c62; }
#dyecontrol-app .summary-row > td { padding: 8px 14px; white-space: normal; overflow-wrap: anywhere; }
#dyecontrol-app .summary-row:is(:hover,.opened) > td { background: #edf6f4; }
.expand { display: inline-flex; align-items: center; gap: 12px; border: 0; background: transparent; color: #243c42; cursor: pointer; padding: 2px 0; text-align: left; }.expand svg { color: #527675; width: 13px; }.opened .expand svg { transform: rotate(90deg); }
.expand time { display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 12px; }.expand strong { font-size: 15px; }.expand small { color: #52666e; font-size: 12px; }
.machine-code { font: 600 13px Consolas, monospace; }.record-status { display: inline-flex; align-items: center; gap: 6px; padding: 3px 8px; border-radius: 4px; background: #e5f0f4; color: #2f5c6e; font-size: 12px; }.record-status.pending { background: #eff1f2; color: #536069; }.record-status::before { content: ''; width: 6px; height: 6px; background: currentColor; border-radius: 50%; flex: none; }
#dyecontrol-app .detail-row > td { padding: 12px 14px 16px; background: #f5f9f8; border-left: 3px solid #40857d; }.detail-head { margin-bottom: 9px; }.detail-row .tbl-wrap { max-height: 23rem; background: white; }.detail-row .reading { font-weight: 700; font-variant-numeric: tabular-nums; }
.journal .pager button { width: 32px; height: 30px; display: grid; place-items: center; }.journal .pager button:disabled { opacity: .45; }
@media (max-width: 880px) { #dyecontrol-app .inspection-filters { grid-template-columns: repeat(2,minmax(0,1fr)); } .query { justify-self: start; } }
@media (max-width: 560px) { .journal { padding: 12px 8px; }.journal h2 { font-size: 18px; } #dyecontrol-app .inspection-filters { gap: 8px; } .choice-menu { max-width: 100%; } .expand { gap: 5px; }.expand time { flex-direction: column; } #dyecontrol-app .summary-row > td,#dyecontrol-app .inspection-summary > thead th { padding: 8px; } }
.summary-row { cursor: pointer; }
</style>