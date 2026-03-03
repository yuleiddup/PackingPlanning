<template>
  <div class="profile-page">
    <div class="page-header">
      <h1>个人信息</h1>
      <p class="page-description">管理您的个人信息和账户设置</p>
    </div>
    
    <div class="profile-content">
      <el-row :gutter="24">
        <!-- 左侧个人信息 -->
        <el-col :span="16">
          <el-card class="profile-card">
            <template #header>
              <div class="card-header">
                <span>基本信息</span>
                <el-button type="text" @click="editProfile">编辑</el-button>
              </div>
            </template>
            
            <div class="profile-form">
              <el-form 
                :model="profileForm" 
                :rules="profileRules"
                ref="profileFormRef"
                label-width="100px"
                :disabled="!editingProfile"
              >
                <el-form-item label="用户名" prop="username">
                  <el-input v-model="profileForm.username" />
                </el-form-item>
                
                <el-form-item label="姓名" prop="full_name">
                  <el-input v-model="profileForm.full_name" />
                </el-form-item>
                
                <el-form-item label="邮箱" prop="email">
                  <el-input v-model="profileForm.email" />
                </el-form-item>
                
                <el-form-item label="角色" prop="role">
                  <el-input v-model="profileForm.role" disabled />
                </el-form-item>
                
                <el-form-item v-if="editingProfile">
                  <el-button type="primary" @click="saveProfile" :loading="saving">
                    保存
                  </el-button>
                  <el-button @click="cancelEdit">取消</el-button>
                </el-form-item>
              </el-form>
            </div>
          </el-card>
          
          <!-- 密码修改 -->
          <el-card class="profile-card" style="margin-top: 20px;">
            <template #header>
              <div class="card-header">
                <span>安全设置</span>
              </div>
            </template>
            
            <div class="security-section">
              <div class="security-item">
                <div class="item-info">
                  <h4>登录密码</h4>
                  <p>安全性高的密码可以使账户更安全</p>
                </div>
                <div class="item-action">
                  <el-button @click="showChangePasswordDialog = true">
                    修改密码
                  </el-button>
                </div>
              </div>
              
              <div class="security-item">
                <div class="item-info">
                  <h4>账户创建时间</h4>
                  <p>{{ formatDate(userInfo.created_at) }}</p>
                </div>
              </div>
              
              <div class="security-item">
                <div class="item-info">
                  <h4>账户状态</h4>
                  <p>
                    <el-tag :type="userInfo.is_active ? 'success' : 'danger'" size="small">
                      {{ userInfo.is_active ? '正常' : '禁用' }}
                    </el-tag>
                  </p>
                </div>
              </div>
            </div>
          </el-card>
        </el-col>
        
        <!-- 右侧头像和统计 -->
        <el-col :span="8">
          <el-card class="profile-card">
            <template #header>
              <div class="card-header">
                <span>头像</span>
              </div>
            </template>
            
            <div class="avatar-section">
              <div class="avatar-container">
                <el-avatar :size="120" :src="userInfo.avatar">
                  <span class="avatar-text">{{ getAvatarText() }}</span>
                </el-avatar>
              </div>
              <div class="avatar-actions">
                <el-button size="small" @click="uploadAvatar">更换头像</el-button>
              </div>
            </div>
          </el-card>
          
          <el-card class="profile-card" style="margin-top: 20px;">
            <template #header>
              <div class="card-header">
                <span>使用统计</span>
              </div>
            </template>
            
            <div class="stats-section">
              <div class="stat-item">
                <div class="stat-number">{{ userStats.created_plans || 0 }}</div>
                <div class="stat-label">创建的方案</div>
              </div>
              <div class="stat-item">
                <div class="stat-number">{{ userStats.approved_plans || 0 }}</div>
                <div class="stat-label">审批的方案</div>
              </div>
              <div class="stat-item">
                <div class="stat-number">{{ userStats.total_containers || 0 }}</div>
                <div class="stat-label">管理的容器</div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>
    
    <!-- 修改密码对话框 -->
    <el-dialog
      title="修改密码"
      v-model="showChangePasswordDialog"
      width="500px"
    >
      <el-form 
        :model="passwordForm" 
        :rules="passwordRules"
        ref="passwordFormRef"
        label-width="100px"
      >
        <el-form-item label="当前密码" prop="current_password">
          <el-input 
            type="password" 
            v-model="passwordForm.current_password"
            show-password
            placeholder="请输入当前密码"
          />
        </el-form-item>
        
        <el-form-item label="新密码" prop="new_password">
          <el-input 
            type="password" 
            v-model="passwordForm.new_password"
            show-password
            placeholder="请输入新密码"
          />
        </el-form-item>
        
        <el-form-item label="确认密码" prop="confirm_password">
          <el-input 
            type="password" 
            v-model="passwordForm.confirm_password"
            show-password
            placeholder="请再次输入新密码"
          />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showChangePasswordDialog = false">取消</el-button>
        <el-button 
          type="primary" 
          @click="changePassword" 
          :loading="changingPassword"
        >
          修改密码
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { userApi } from '@/api/user'

// 响应式数据
const editingProfile = ref(false)
const saving = ref(false)
const changingPassword = ref(false)
const showChangePasswordDialog = ref(false)
const profileFormRef = ref()
const passwordFormRef = ref()

// 用户信息
const userInfo = ref({
  id: null,
  username: '',
  full_name: '',
  email: '',
  role: '',
  is_active: true,
  created_at: null,
  updated_at: null
})

// 用户统计
const userStats = ref({
  created_plans: 0,
  approved_plans: 0,
  total_materials: 0,
  total_containers: 0
})

// 个人信息表单
const profileForm = ref({
  username: '',
  full_name: '',
  email: '',
  role: ''
})

// 原始个人信息（用于取消编辑时恢复）
const originalProfile = ref({})

// 密码修改表单
const passwordForm = ref({
  current_password: '',
  new_password: '',
  confirm_password: ''
})

// 表单验证规则
const profileRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' }
  ],
  full_name: [
    { required: true, message: '请输入姓名', trigger: 'blur' }
  ],
  email: [
    { type: 'email', message: '请输入正确的邮箱地址', trigger: 'blur' }
  ]
}

const passwordRules = {
  current_password: [
    { required: true, message: '请输入当前密码', trigger: 'blur' }
  ],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
  ],
  confirm_password: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    {
      validator: (rule, value, callback) => {
        if (value !== passwordForm.value.new_password) {
          callback(new Error('两次输入的密码不一致'))
        } else {
          callback()
        }
      },
      trigger: 'blur'
    }
  ]
}

// 方法
const loadUserInfo = async () => {
  try {
    const response = await userApi.getCurrentUser()
    userInfo.value = response.data
    
    // 填充表单数据
    profileForm.value = {
      username: userInfo.value.username,
      full_name: userInfo.value.full_name || '',
      email: userInfo.value.email || '',
      role: userInfo.value.role || ''
    }
    
    // 保存原始数据
    originalProfile.value = { ...profileForm.value }
    
  } catch (error) {
    console.error('加载用户信息失败:', error)
    ElMessage.error('加载用户信息失败')
  }
}

const loadUserStats = async () => {
  try {
    const response = await userApi.getUserStats()
    userStats.value = response.data || {}
  } catch (error) {
    console.error('加载用户统计失败:', error)
  }
}

const editProfile = () => {
  editingProfile.value = true
}

const cancelEdit = () => {
  editingProfile.value = false
  profileForm.value = { ...originalProfile.value }
}

const saveProfile = async () => {
  if (!profileFormRef.value) return
  
  try {
    await profileFormRef.value.validate()
    
    saving.value = true
    
    await userApi.updateProfile(profileForm.value)
    
    ElMessage.success('个人信息更新成功')
    editingProfile.value = false
    originalProfile.value = { ...profileForm.value }
    
    // 重新加载用户信息
    await loadUserInfo()
    
  } catch (error) {
    console.error('更新个人信息失败:', error)
    ElMessage.error('更新个人信息失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    saving.value = false
  }
}

const changePassword = async () => {
  if (!passwordFormRef.value) return
  
  try {
    await passwordFormRef.value.validate()
    
    changingPassword.value = true
    
    await userApi.changePassword({
      old_password: passwordForm.value.current_password,
      new_password: passwordForm.value.new_password
    })
    
    ElMessage.success('密码修改成功')
    showChangePasswordDialog.value = false
    
    // 清空表单
    passwordForm.value = {
      current_password: '',
      new_password: '',
      confirm_password: ''
    }
    
  } catch (error) {
    console.error('修改密码失败:', error)
    ElMessage.error('修改密码失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    changingPassword.value = false
  }
}

const uploadAvatar = () => {
  // TODO: 实现头像上传功能
  ElMessage.info('头像上传功能待实现')
}

const getAvatarText = () => {
  const name = userInfo.value.full_name || userInfo.value.username
  return name ? name.charAt(0).toUpperCase() : 'U'
}

const formatDate = (dateString) => {
  if (!dateString) return '从未登录'
  return new Date(dateString).toLocaleString('zh-CN')
}

// 初始化
onMounted(() => {
  loadUserInfo()
  loadUserStats()
})
</script>

<style scoped>
.profile-page {
  padding: 24px;
  background: #f5f7fa;
  min-height: 100vh;
}

.page-header {
  margin-bottom: 24px;
}

.page-header h1 {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 8px 0;
}

.page-description {
  color: #606266;
  font-size: 14px;
  margin: 0;
}

.profile-card {
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.profile-form {
  padding-top: 20px;
}

.security-section {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.security-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 0;
  border-bottom: 1px solid #f0f0f0;
}

.security-item:last-child {
  border-bottom: none;
}

.item-info h4 {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 4px 0;
}

.item-info p {
  font-size: 13px;
  color: #606266;
  margin: 0;
}

.avatar-section {
  text-align: center;
  padding: 20px 0;
}

.avatar-container {
  margin-bottom: 20px;
}

.avatar-text {
  font-size: 36px;
  font-weight: 600;
  color: #409eff;
}

.stats-section {
  display: flex;
  justify-content: space-around;
  padding: 20px 0;
}

.stat-item {
  text-align: center;
}

.stat-number {
  font-size: 24px;
  font-weight: 600;
  color: #409eff;
  margin-bottom: 8px;
}

.stat-label {
  font-size: 13px;
  color: #606266;
}
</style>