<template>
  <div class="layout">
    <div class="layout-header">
      <div class="flex-between" style="width: 100%">
        <div class="flex">
          <h1 style="margin: 0; font-size: 20px; color: #333;">装箱清单管理系统</h1>
        </div>
        <div class="flex">
          <el-dropdown @command="handleCommand">
            <span class="user-info">
              <el-icon><User /></el-icon>
              {{ authStore.userName }}
              <el-icon class="el-icon--right"><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">个人信息</el-dropdown-item>
                <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>
    </div>
    
    <div class="layout-content">
      <div class="layout-sidebar" :class="{ collapsed: sidebarCollapsed }">
        <div class="sidebar-toggle" @click="toggleSidebar">
          <el-icon>
            <Expand v-if="sidebarCollapsed" />
            <Fold v-else />
          </el-icon>
        </div>
        <el-menu
          :default-active="$route.path"
          :router="true"
          mode="vertical"
          :collapse="sidebarCollapsed"
        >
          <el-menu-item index="/dashboard">
            <el-icon><Odometer /></el-icon>
            <span>仪表板</span>
          </el-menu-item>
          
          <el-menu-item index="/projects">
            <el-icon><Folder /></el-icon>
            <span>项目管理</span>
          </el-menu-item>
          
          <el-menu-item index="/materials">
            <el-icon><Box /></el-icon>
            <span>物料管理</span>
          </el-menu-item>
          
          <el-menu-item index="/packing-plans">
            <el-icon><List /></el-icon>
            <span>装箱方案</span>
          </el-menu-item>
          
          <!-- 用户管理 - 仅管理员可见 -->
          <el-menu-item v-if="authStore.isAdmin" index="/users">
            <el-icon><User /></el-icon>
            <span>用户管理</span>
          </el-menu-item>
          
          <!-- 系统设置 - 仅管理员可见 -->
          <el-menu-item v-if="authStore.isAdmin" index="/settings">
            <el-icon><Setting /></el-icon>
            <span>系统设置</span>
          </el-menu-item>
        </el-menu>
      </div>
      
      <div class="layout-main">
        <router-view :key="$route.fullPath" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import { useAuthStore } from '@/store/auth'
import { useRouter, useRoute } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import {
  Expand, Fold, Setting, Odometer, Folder, Box, List, User, ArrowDown
} from '@element-plus/icons-vue'
import { settingsApi } from '@/api/settings'

const authStore = useAuthStore()
const router = useRouter()
const route = useRoute()
const sidebarCollapsed = ref(false)

// Load sidebar setting from backend
const loadSidebarSetting = async () => {
  try {
    const response = await settingsApi.getSettings('system_config')
    const settings = response.data || []

    const sidebarSetting = settings.find(s => s.key === 'ui.sidebarCollapsed')
    if (sidebarSetting) {
      const value = JSON.parse(sidebarSetting.value)
      sidebarCollapsed.value = value
      console.log('[Layout] Loaded sidebar setting:', value)
    }
  } catch (error) {
    console.error('[Layout] Failed to load sidebar setting:', error)
  }
}

// Initialize on mount
onMounted(() => {
  loadSidebarSetting()
})

// 监听路由变化
watch(() => route.path, (newPath, oldPath) => {
  console.log('Layout: 路由变化从', oldPath, '到', newPath)
  console.log('Layout: 当前路由信息', {
    path: route.path,
    name: route.name,
    params: route.params,
    query: route.query
  })
}, { immediate: true })

const toggleSidebar = () => {
  sidebarCollapsed.value = !sidebarCollapsed.value
}

const handleCommand = async (command) => {
  switch (command) {
    case 'profile':
      router.push('/profile')
      break
    case 'logout':
      try {
        await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        })
        authStore.logout()
        router.push('/login')
      } catch {
        // 用户取消
      }
      break
  }
}
</script>

<style scoped>
.user-info {
  display: flex;
  align-items: center;
  cursor: pointer;
  padding: 8px 12px;
  border-radius: 4px;
  transition: background-color 0.3s;
}

.user-info:hover {
  background-color: #f5f5f5;
}

.el-menu {
  border: none;
}

.el-menu-item {
  height: 48px;
  line-height: 48px;
}

.el-menu-item.is-active {
  background-color: #e6f7ff;
  border-right: 3px solid #1890ff;
}

.sidebar-toggle {
  position: absolute;
  top: 10px;
  right: -12px;
  width: 24px;
  height: 24px;
  background: #f0f0f0;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.3s;
  border: 1px solid #ddd;
  z-index: 1000;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.layout-sidebar.collapsed .sidebar-toggle {
  right: -12px;
}

.sidebar-toggle:hover {
  background: #e0e0e0;
}

.layout-sidebar {
  position: relative;
  transition: width 0.3s ease;
}

.layout-sidebar.collapsed {
  width: 64px;
}
</style>