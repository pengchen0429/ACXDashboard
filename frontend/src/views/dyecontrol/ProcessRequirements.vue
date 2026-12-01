<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { EditPen, Operation } from '@element-plus/icons-vue'

const props = defineProps<{url?: string; csrf?: string}>()
type Parameter = {id: string; machine: string; item_no: string; item_name: string; unit: string | null; control_type: string | null}
const fields = {setup_value: '设定值', tolerance_min: '公差下限', tolerance_max: '公差上限'}
type Values = Record<keyof typeof fields, string | null>
type Row = Omit<Parameter, 'unit'> & Values & {product_code: string}
const products = ref<string[]>([]), parameters = ref<Parameter[]>([]), rows = ref<Row[]>([])
const draftName = ref(''), product = ref(''), code = ref(''), machine = ref(''), parameterId = ref('')
const values = reactive({setup_value: '', tolerance_min: '', tolerance_max: ''})
const machines = computed(() => [...new Set(parameters.value.map(point => point.machine))])
const points = computed(() => parameters.value.filter(point => point.machine === machine.value))
const point = computed(() => points.value.find(item => item.id === parameterId.value))
const current = computed(() => rows.value.find(row => row.product_code === code.value && row.machine === machine.value && row.item_no === point.value?.item_no))
const canEdit = ref(false), loaded = ref(false), busy = ref(false), error = ref(''), notice = ref('')
const controller = new AbortController()
watch(current, row => { for (const key of Object.keys(fields) as (keyof Values)[]) values[key] = row?.[key] ?? '' }, {flush: 'sync'})
function selectRow(row: Row) {
  code.value = row.product_code; machine.value = row.machine
  parameterId.value = points.value.find(item => item.item_no === row.item_no)?.id ?? ''
}
async function api(query = '', init?: RequestInit) {
  if (!props.url) throw new Error('工艺参数接口未配置。')
  const response = await fetch(props.url + query, {...init, signal: controller.signal})
  if (response.redirected) throw new Error('登录已过期，请重新登录。')
  const data = await response.json().catch(() => null)
  if (!response.ok || !data) throw new Error(data?.error || '工艺参数请求失败。')
  return data
}
async function run(action: () => Promise<void>) {
  if (busy.value) return
  busy.value = true; error.value = ''; notice.value = ''
  try { await action() } catch (reason) { error.value = reason instanceof Error ? reason.message : '请求失败。' } finally { busy.value = false }
}
async function refresh(name: string) {
  const data = await api('?' + new URLSearchParams({product: name})); rows.value = data.records; product.value = name
}
async function openProduct() {
  await refresh(draftName.value); code.value = rows.value[0]?.product_code ?? ''; machine.value = machines.value[0] ?? ''; parameterId.value = ''
  Object.assign(values, {setup_value: '', tolerance_min: '', tolerance_max: ''})
}
async function initialize() {
  const data = await api(); products.value = data.products; parameters.value = data.parameters; canEdit.value = data.can_edit; loaded.value = true
  if (products.value.length) { draftName.value = products.value[0]!; await openProduct() }
}
async function save() {
  if (!props.csrf || !canEdit.value || draftName.value !== product.value) throw new Error('无法保存，请重新打开该产品。')
  if (!Object.values(values).some(value => value !== '')) throw new Error('请至少填写一项工艺数值。')
  const body = new URLSearchParams({product_name: product.value, product_code: code.value, parameter_id: parameterId.value, ...values})
  await api('', {method: 'POST', headers: {'X-CSRFToken': props.csrf}, body}); notice.value = '工艺要求已保存。'
  if (!products.value.includes(product.value)) products.value.push(product.value)
  await refresh(product.value)
}
onMounted(() => void run(initialize)); onBeforeUnmount(() => controller.abort())
</script>

<template>
  <section class="requirements"><header><h2><Operation />工艺参数</h2><small v-if="loaded && !canEdit">只读</small></header>
    <form class="lookup" @submit.prevent="run(openProduct)"><label>产品名称<input v-model.trim="draftName" list="process-products" required maxlength="100" :disabled="busy || !loaded"></label><datalist id="process-products"><option v-for="name in products" :key="name" :value="name" /></datalist><button :disabled="busy || !loaded">查看产品</button></form>
    <p v-if="error" role="alert">{{ error }} <button v-if="!loaded" @click="run(initialize)">重试</button></p><p v-if="notice" role="status">{{ notice }}</p><p v-if="busy" role="status">处理中…</p>
    <template v-if="product && product === draftName">
      <h3>{{ product }} <small>已设 {{ rows.length }} 项</small></h3>
      <form v-if="canEdit" @submit.prevent="run(save)"><fieldset :disabled="busy"><label>产品编码<input v-model.trim="code" required maxlength="50"></label><label>机器<select v-model="machine" @change="parameterId = ''"><option v-for="name in machines" :key="name">{{ name }}</option></select></label><label>参数<select v-model="parameterId" required><option value="" disabled>选择参数</option><option v-for="item in points" :key="item.id" :value="item.id">{{ item.item_no }} · {{ item.item_name }}</option></select></label>
        <label v-for="(label,key) in fields" :key="key">{{ label }}{{ point?.unit ? ` (${point.unit})` : '' }}<input v-model.trim="values[key]" inputmode="decimal" pattern="-?[0-9]+(\.[0-9]{1,4})?" maxlength="20"></label><button class="save" :disabled="!parameterId">{{ current ? '更新工艺要求' : '保存工艺要求' }}</button></fieldset></form>
      <div v-if="rows.length" class="tbl-wrap"><table class="tbl"><thead><tr><th>产品编码</th><th>机器</th><th>参数名称</th><th v-for="label in fields" :key="label">{{ label }}</th><th>控制类型</th><th v-if="canEdit">编辑</th></tr></thead><tbody><tr v-for="row in rows" :key="row.id"><td>{{ row.product_code }}</td><td>{{ row.machine }}</td><td>{{ row.item_no }} · {{ row.item_name }}</td><td v-for="(_,key) in fields" :key="key">{{ row[key] ?? '—' }}</td><td>{{ row.control_type || '—' }}</td><td v-if="canEdit"><button type="button" :disabled="busy" title="编辑工艺要求" aria-label="编辑工艺要求" @click="selectRow(row)"><EditPen /></button></td></tr></tbody></table></div>
      <p v-else>该产品暂无工艺要求。</p>
    </template>
  </section>
</template>

<style scoped>
.requirements{background:#fff;padding:18px 22px;color:#253e44}.requirements header,.requirements h2,.lookup,.requirements h3{display:flex;align-items:center;gap:10px}.requirements header,.requirements h3{justify-content:space-between}.requirements header{border-bottom:2px solid #24756f;padding-bottom:12px}.requirements h2{margin:0;font-size:21px}.requirements svg{width:19px;height:19px}.requirements small{font-weight:400;font-size:12px;color:#546972}.lookup{align-items:end;border-bottom:1px solid #dbe5e3;padding:15px 0}.requirements label{display:grid;gap:5px;min-width:0;font-size:12px;color:#445e65}.requirements input,.requirements select,.requirements button{padding:7px 10px;border:1px solid #bbcdd0;background:#fbfdfc;color:#29444a;border-radius:5px;font:inherit;min-width:0}.requirements button{cursor:pointer}.requirements button:disabled{opacity:.55}.requirements h3{font-size:16px;margin:16px 0}.requirements fieldset{border:0;padding:0;margin:0 0 16px;display:grid;gap:10px;align-items:end;grid-template-columns:repeat(3,minmax(0,1fr))}.requirements .save{background:#216c64;color:white}.requirements p[role=alert]{color:#9c3240}.requirements td button{display:grid;place-items:center}.requirements .tbl-wrap{max-width:100%;overflow:auto}@media(max-width:700px){.requirements{padding:12px 8px}.requirements fieldset{grid-template-columns:repeat(2,minmax(0,1fr))}.lookup label{flex:1}}
</style>