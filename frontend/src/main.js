import { createApp } from 'vue'
import App from './App.vue'
import './style.css'
import { initTheme } from './lib/useTheme'
import { router } from './router'

initTheme()
createApp(App).use(router).mount('#app')
