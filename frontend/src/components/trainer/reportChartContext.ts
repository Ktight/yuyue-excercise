import type { ComputedRef,InjectionKey } from 'vue'

export interface ReportChartData {
  ratingLabels:string[]
  ratingValues:number[]
  feelingValues:number[]
}

export const reportChartKey:InjectionKey<ComputedRef<ReportChartData|null>>=Symbol('report-chart-data')
