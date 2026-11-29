import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '@/views/HomeView.vue'
import AgentView from '@/views/AgentView.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: HomeView },
    { path: '/agente', name: 'agente', component: AgentView },
  ],
  scrollBehavior() {
    return { top: 0 }
  },
})
