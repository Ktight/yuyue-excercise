import { createPinia } from 'pinia'
import Vant from 'vant'
import { showToast } from 'vant'
import 'vant/lib/index.css'
import { createApp } from 'vue'

import App from '@/App.vue'
import { configureServerErrorHandler } from '@/api/client'
import { installAuthenticationFailureHandler } from '@/auth/installAuthenticationFailureHandler'
import { createAppRouter } from '@/router'
import '@/styles.css'

const app = createApp(App)
const pinia = createPinia()
const router = createAppRouter(pinia)

installAuthenticationFailureHandler(pinia, router)
configureServerErrorHandler((message) => showToast(message))

app.use(pinia)
app.use(router)
app.use(Vant)
app.mount('#app')
