<script setup lang="ts">
import Chart from 'chart.js/auto'
import { nextTick,onBeforeUnmount,onMounted,ref,watch } from 'vue'

const props=defineProps<{type:'bar'|'line'|'doughnut';labels:string[];values:number[];label:string}>()
const canvas=ref<HTMLCanvasElement|null>(null)
let chart:Chart|null=null
function render(){chart?.destroy();chart=null;try{const context=canvas.value?.getContext?.('2d');if(!context)return;chart=new Chart(context,{type:props.type,data:{labels:props.labels,datasets:[{label:props.label,data:props.values,borderColor:'#4775bd',backgroundColor:props.type==='doughnut'?['#5b8def','#68b88e','#edb95f']:props.type==='line'?'rgba(71,117,189,.18)':'#78a0dc',fill:props.type==='line',tension:.25}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:props.type==='doughnut'}}}})}catch{chart=null}}
watch(()=>[props.type,props.label,props.labels,props.values],()=>void nextTick(render),{deep:true})
onMounted(render);onBeforeUnmount(()=>chart?.destroy())
</script>
<template><div class="fact-chart" role="img" :aria-label="label"><canvas ref="canvas"/><p v-if="!values.length">暂无可绘制数据</p></div></template>
<style scoped>.fact-chart{position:relative;min-height:220px}.fact-chart canvas{width:100%!important;height:220px!important}.fact-chart p{position:absolute;inset:0;display:grid;place-items:center;color:#737b89}</style>
