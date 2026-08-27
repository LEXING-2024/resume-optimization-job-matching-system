import { createRouter, createWebHistory } from 'vue-router'
import Home from '../views/Home.vue'
import History from '../views/History.vue'
import JobListView from '../views/JobList.vue'  // 新增岗位信息页面

const router = createRouter({
  history: createWebHistory(),
  routes:[
    { path: '/', name: 'Home', component: Home },
    { path: '/history', name: 'History', component: History },
    { path: '/jobs', name: 'jobs', component: JobListView }// 新增
  ]
})

export default router



