import { createApp } from 'vue'

const App = {
  template: `
    <div>
      <h1>Vue 应用测试</h1>
      <p>如果你看到这个页面，说明 Vue 应用正常运行</p>
      <router-view />
    </div>
  `
}

import router from './router/test.js'

const app = createApp(App)
app.use(router)
app.mount('#app')