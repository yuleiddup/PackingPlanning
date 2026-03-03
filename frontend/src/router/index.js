import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/store/auth'

// 布局组件
const Layout = () => import('@/components/Layout/index.vue')

// 页面组件
const Login = () => import('@/views/Login/index.vue')
const Dashboard = () => import('@/views/Dashboard/index.vue')
const Projects = () => import('@/views/Projects/index.vue')
const Materials = () => import('@/views/Materials/index.vue')
const PackingPlans = () => import('@/views/PackingPlans/IndexRefactored.vue')
const PackingPlanDetail = () => import('@/views/PackingPlans/Detail.vue')
const PlanEditor = () => import('@/views/PackingPlans/PlanEditorRefactored.vue') // Plan C: 使用重构版本
const PlanEditorOld = () => import('@/views/PackingPlans/PlanEditor.vue') // 保留旧版本用于对比
const RecycleBin = () => import('@/views/PackingPlans/RecycleBin.vue')
const PlanCompare = () => import('@/views/PackingPlans/Compare.vue')
const ProjectMaterialCompare = () => import('@/views/Projects/MaterialCompare.vue')
const BoxCodes = () => import('@/views/BoxCodes/index.vue')
const Users = () => import('@/views/Users/index.vue')
const SelectTest = () => import('@/views/Debug/SelectTest.vue')
const Settings = () => import('@/views/Settings/index.vue')
const Profile = () => import('@/views/Profile/index.vue')

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: Login,
    meta: { requiresAuth: false }
  },
  {
    path: '/',
    component: Layout,
    redirect: '/dashboard',
    meta: { requiresAuth: true },
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: Dashboard,
        meta: { title: '仪表板' }
      },
      {
        path: 'projects',
        name: 'Projects',
        component: Projects,
        meta: { title: '项目管理' }
      },
      {
        path: 'projects/material-compare',
        name: 'ProjectMaterialCompare',
        component: ProjectMaterialCompare,
        meta: { title: '项目物料对比' }
      },
      {
        path: 'materials',
        name: 'Materials',
        component: Materials,
        meta: { title: '物料管理' }
      },
      {
        path: 'packing-plans',
        name: 'PackingPlans',
        component: PackingPlans,
        meta: { title: '装箱方案' }
      },
      {
        path: 'packing-plans/:id',
        name: 'PackingPlanDetail',
        component: PackingPlanDetail,
        meta: { title: '装箱方案详情' }
      },
      {
        path: 'packing-plans/recycle-bin',
        name: 'RecycleBin',
        component: RecycleBin,
        meta: { title: '回收站' }
      },
      {
        path: 'packing-plans/compare',
        name: 'PlanCompare',
        component: PlanCompare,
        meta: { title: '方案对比' }
      },
      {
        path: 'box-codes',
        name: 'BoxCodes',
        component: BoxCodes,
        meta: { title: '箱号编码管理' }
      },
      {
        path: 'users',
        name: 'Users',
        component: Users,
        meta: { title: '用户管理', requiresAdmin: true }
      },
      {
        path: 'debug/select-test',
        name: 'SelectTest',
        component: SelectTest,
        meta: { title: 'Select测试' }
      },
      {
        path: 'settings',
        name: 'Settings',
        component: Settings,
        meta: { title: '系统设置', requiresAdmin: true }
      },
      {
        path: 'profile',
        name: 'Profile',
        component: Profile,
        meta: { title: '个人信息' }
      }
    ]
  },
  // 全屏编辑器页面（不包含布局）
  {
    path: '/packing-plans/:id/edit',
    name: 'PlanEditor',
    component: PlanEditor,
    meta: { title: '方案编辑', requiresAuth: true, fullscreen: true }
  },
  {
    path: '/packing-plans/:id/edit-old',
    name: 'PlanEditorOld',
    component: PlanEditorOld,
    meta: { title: '方案编辑（旧版）', requiresAuth: true, fullscreen: true }
  },
  {
    path: '/popup/packing-plans/:id/edit',
    name: 'PlanEditorPopup',
    component: PlanEditor,
    meta: { title: '方案编辑', requiresAuth: true, isPopup: true }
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

// 路由守卫
router.beforeEach((to, from, next) => {
  console.log('路由守卫: 导航从', from.path, '到', to.path)
  
  const authStore = useAuthStore()
  console.log('认证状态:', {
    isAuthenticated: authStore.isAuthenticated,
    userRole: authStore.userRole,
    toRequiresAuth: to.meta.requiresAuth,
    toRequiresAdmin: to.meta.requiresAdmin
  })
  
  // 如果访问的是登录页面
  if (to.path === '/login') {
    if (authStore.isAuthenticated) {
      console.log('已登录用户访问登录页，重定向到首页')
      next('/')
    } else {
      console.log('未登录用户访问登录页，允许访问')
      next()
    }
    return
  }
  
  // 如果访问需要认证的页面但未登录
  if (to.meta.requiresAuth !== false && !authStore.isAuthenticated) {
    console.log('未登录用户访问需要认证的页面，重定向到登录页')
    next('/login')
    return
  }
  
  // 检查管理员权限
  if (to.meta.requiresAdmin && authStore.userRole !== 'admin') {
    console.log('非管理员用户访问管理员页面，重定向到首页')
    next({ 
      path: '/', 
      replace: true 
    })
    return
  }
  
  console.log('路由守卫检查通过，允许导航')
  next()
})

// 路由后置守卫
router.afterEach((to, from) => {
  console.log('路由导航完成: 从', from.path, '到', to.path)
  
  // 设置页面标题
  if (to.meta.title) {
    document.title = `${to.meta.title} - 装箱清单管理系统`
  } else {
    document.title = '装箱清单管理系统'
  }
})

export default router