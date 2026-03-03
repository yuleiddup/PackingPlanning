<template>
  <div class="users-page">
    <div class="page-header">
      <h1>用户管理</h1>
      <div class="header-actions">
        <button class="btn btn-primary" @click="showCreateDialog = true">
          新建用户
        </button>
      </div>
    </div>
    
    <div class="users-list">
      <div class="search-bar">
        <input 
          v-model="searchKeyword" 
          type="text" 
          placeholder="搜索用户..."
          class="search-input"
        />
      </div>
      
      <div class="users-table">
        <table>
          <thead>
            <tr>
              <th style="width: 15%">用户名</th>
              <th style="width: 15%">姓名</th>
              <th style="width: 20%">邮箱</th>
              <th style="width: 10%">角色</th>
              <th style="width: 10%">状态</th>
              <th style="width: 15%">创建时间</th>
              <th style="width: 25%">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="user in filteredUsers" :key="user.id">
              <td>{{ user.username }}</td>
              <td>{{ user.name }}</td>
              <td>{{ user.email }}</td>
              <td>
                <span :class="getRoleClass(user.role)">
                  {{ getRoleText(user.role) }}
                </span>
              </td>
              <td>
                <span :class="getStatusClass(user.is_active)">
                  {{ user.is_active ? '激活' : '禁用' }}
                </span>
              </td>
              <td>{{ formatDate(user.created_at) }}</td>
              <td>
                <button class="btn btn-sm btn-secondary" @click="editUser(user)">
                  编辑
                </button>
                <button 
                  v-if="user.username !== 'admin'"
                  class="btn btn-sm btn-danger" 
                  @click="deleteUser(user)"
                >
                  删除
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 创建/编辑用户对话框 -->
    <div v-if="showCreateDialog" class="modal">
      <div class="modal-content user-dialog">
        <h3>{{ editingUser ? '编辑用户' : '新建用户' }}</h3>
        <form @submit.prevent="saveUser">
          <div class="form-row">
            <div class="form-group">
              <label>用户名 <span class="required">*</span></label>
              <input
                v-model="userForm.username"
                type="text"
                required
                placeholder="请输入用户名"
                :disabled="editingUser"
              />
            </div>
            <div class="form-group">
              <label>姓名 <span class="required">*</span></label>
              <input v-model="userForm.name" type="text" required placeholder="请输入姓名" />
            </div>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>邮箱 <span class="required">*</span></label>
              <input v-model="userForm.email" type="email" required placeholder="请输入邮箱" />
            </div>
            <div class="form-group">
              <label>角色 <span class="required">*</span></label>
              <select v-model="userForm.role" required>
                <option value="">请选择角色</option>
                <option value="admin">管理员</option>
                <option value="manager">经理</option>
                <option value="operator">操作员</option>
                <option value="viewer">查看者</option>
              </select>
            </div>
          </div>
          <div v-if="!editingUser" class="form-row">
            <div class="form-group">
              <label>密码 <span class="required">*</span></label>
              <input v-model="userForm.password" type="password" required placeholder="请输入密码" />
            </div>
            <div class="form-group">
              <label>确认密码 <span class="required">*</span></label>
              <input v-model="userForm.confirmPassword" type="password" required placeholder="请再次输入密码" />
            </div>
          </div>
          <div class="form-row">
            <div class="form-group checkbox-group">
              <label>
                <input
                  v-model="userForm.is_active"
                  type="checkbox"
                />
                激活用户
              </label>
            </div>
          </div>
          <div class="form-actions">
            <button type="button" class="btn btn-secondary" @click="closeDialog">
              取消
            </button>
            <button type="submit" class="btn btn-primary">
              {{ editingUser ? '更新' : '创建' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { userApi } from '@/services/users'

export default {
  name: 'Users',
  setup() {
    const users = ref([])
    const searchKeyword = ref('')
    const showCreateDialog = ref(false)
    const editingUser = ref(null)
    
    const userForm = reactive({
      username: '',
      name: '',
      email: '',
      role: '',
      password: '',
      confirmPassword: '',
      is_active: true
    })

    const filteredUsers = computed(() => {
      if (!searchKeyword.value) return users.value
      return users.value.filter(user => 
        user.username.toLowerCase().includes(searchKeyword.value.toLowerCase()) ||
        user.name.toLowerCase().includes(searchKeyword.value.toLowerCase()) ||
        user.email.toLowerCase().includes(searchKeyword.value.toLowerCase())
      )
    })

    const loadUsers = async () => {
      try {
        const response = await userApi.getUsers()
        console.log('用户列表响应:', response.data)
        users.value = response.data || []
        // 调试每个用户的状态
        users.value.forEach(user => {
          console.log(`用户 ${user.username}: is_active=${user.is_active}, status=${user.status}`)
        })
      } catch (error) {
        console.error('加载用户列表失败:', error)
        ElMessage.error('加载用户列表失败')
      }
    }

    const editUser = (user) => {
      editingUser.value = user
      Object.assign(userForm, {
        username: user.username,
        name: user.name,
        email: user.email,
        role: user.role,
        is_active: user.is_active,
        password: '',
        confirmPassword: ''
      })
      showCreateDialog.value = true
    }

    const deleteUser = async (user) => {
      try {
        await ElMessageBox.confirm(
          `确定要删除用户 "${user.name}" 吗？`,
          '删除确认',
          {
            confirmButtonText: '确定删除',
            cancelButtonText: '取消',
            type: 'warning'
          }
        )

        await userApi.deleteUser(user.id)
        ElMessage.success('用户删除成功')
        await loadUsers()
      } catch (error) {
        if (error === 'cancel') return
        console.error('删除用户失败:', error)
        ElMessage.error('删除用户失败')
      }
    }

    const saveUser = async () => {
      try {
        if (!editingUser.value && userForm.password !== userForm.confirmPassword) {
          ElMessage.error('两次输入的密码不一致')
          return
        }

        const userData = {
          username: userForm.username,
          name: userForm.name,
          email: userForm.email,
          role: userForm.role,
          is_active: userForm.is_active
        }

        if (!editingUser.value) {
          userData.password = userForm.password
        }

        console.log('发送的用户数据:', userData)

        if (editingUser.value) {
          await userApi.updateUser(editingUser.value.id, userData)
          ElMessage.success('用户更新成功')
        } else {
          await userApi.createUser(userData)
          ElMessage.success('用户创建成功')
        }

        closeDialog()
        await loadUsers()
      } catch (error) {
        console.error('保存用户失败:', error)
        // 获取后端返回的用户友好错误消息
        let errorMessage = '保存用户失败'
        if (error.response?.data?.detail) {
          errorMessage = error.response.data.detail
        } else if (error.message) {
          errorMessage = error.message
        }
        ElMessage.error(errorMessage)
      }
    }

    const closeDialog = () => {
      showCreateDialog.value = false
      editingUser.value = null
      Object.assign(userForm, {
        username: '',
        name: '',
        email: '',
        role: '',
        password: '',
        confirmPassword: '',
        is_active: true
      })
    }

    const getRoleClass = (role) => {
      return {
        'role-admin': role === 'admin',
        'role-manager': role === 'manager',
        'role-operator': role === 'operator',
        'role-viewer': role === 'viewer'
      }
    }

    const getRoleText = (role) => {
      const roleMap = {
        'admin': '管理员',
        'manager': '经理',
        'operator': '操作员',
        'viewer': '查看者'
      }
      return roleMap[role] || role
    }

    const getStatusClass = (isActive) => {
      return {
        'status-active': isActive,
        'status-inactive': !isActive
      }
    }

    const formatDate = (dateString) => {
      if (!dateString) return '-'
      const date = new Date(dateString)
      return date.toLocaleString('zh-CN')
    }

    onMounted(() => {
      loadUsers()
    })

    return {
      users,
      searchKeyword,
      showCreateDialog,
      editingUser,
      userForm,
      filteredUsers,
      loadUsers,
      editUser,
      deleteUser,
      saveUser,
      closeDialog,
      getRoleClass,
      getRoleText,
      getStatusClass,
      formatDate
    }
  }
}
</script>

<style scoped>
.users-page {
  padding: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.search-bar {
  margin-bottom: 20px;
}

.search-input {
  width: 300px;
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 4px;
}

.users-table {
  background: white;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.users-table table {
  width: 100%;
  border-collapse: collapse;
}

.users-table th,
.users-table td {
  padding: 12px;
  text-align: left;
  border-bottom: 1px solid #ddd;
}

.users-table th {
  background-color: #f5f5f5;
  font-weight: bold;
}

.users-table tbody tr:hover {
  background-color: #f5f5f5;
}

.role-admin {
  color: #e74c3c;
  font-weight: bold;
}

.role-user {
  color: #3498db;
}

.status-active {
  color: #27ae60;
}

.status-inactive {
  color: #e74c3c;
}

.btn {
  padding: 8px 16px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  margin-right: 8px;
}

.btn-primary {
  background-color: #007bff;
  color: white;
}

.btn-secondary {
  background-color: #6c757d;
  color: white;
}

.btn-danger {
  background-color: #dc3545;
  color: white;
}

.btn-sm {
  padding: 4px 8px;
  font-size: 12px;
}

.modal {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background-color: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
}

.modal-content {
  background: white;
  padding: 20px;
  border-radius: 8px;
  width: 90%;
  max-width: 500px;
  max-height: 90vh;
  overflow-y: auto;
}

/* 用户对话框特殊样式 - 更宽的布局 */
.modal-content.user-dialog {
  max-width: 650px;
  max-height: none;
  overflow-y: visible;
}

.modal-content.user-dialog h3 {
  margin-top: 0;
  margin-bottom: 20px;
  padding-bottom: 10px;
  border-bottom: 1px solid #eee;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin-bottom: 15px;
}

.form-group {
  margin-bottom: 15px;
}

.form-row .form-group {
  margin-bottom: 0;
}

.form-group label {
  display: block;
  margin-bottom: 5px;
  font-weight: bold;
}

.form-group .required {
  color: #e74c3c;
}

.form-group input,
.form-group select {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 4px;
  box-sizing: border-box;
}

.form-group input[type="checkbox"] {
  width: auto;
  margin-right: 8px;
}

.checkbox-group label {
  display: flex;
  align-items: center;
  font-weight: normal;
}

.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 20px;
  padding-top: 15px;
  border-top: 1px solid #eee;
}
</style>