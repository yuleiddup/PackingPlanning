import { createRouter, createWebHistory } from 'vue-router'

// 简单的测试组件
const TestHome = {
  template: '<div><h1>测试首页</h1><p>如果你看到这个页面，说明路由工作正常</p></div>'
}

const TestLogin = {
  template: '<div><h1>测试登录页</h1><p>这是一个简单的登录页面</p></div>'
}

const routes = [
  {
    path: '/',
    component: TestHome
  },
  {
    path: '/login',
    component: TestLogin
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/'
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router