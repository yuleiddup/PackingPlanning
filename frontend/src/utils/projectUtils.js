/**
 * 项目编号显示工具函数
 */

/**
 * 格式化项目编号用于显示
 * 去掉 Z-1307 前缀，只显示后面的部分
 * @param {string} projectCode - 完整的项目编号
 * @returns {string} - 格式化后的项目编号
 */
export function formatProjectCodeForDisplay(projectCode) {
  if (!projectCode) return ''
  
  // 如果项目编号以 Z-1307 开头，去掉这个前缀
  if (projectCode.startsWith('Z-1307')) {
    return projectCode.replace('Z-1307', '')
  }
  
  return projectCode
}

/**
 * 获取项目显示名称
 * @param {number} projectId - 项目ID
 * @param {Array} projects - 项目列表
 * @returns {string} - 格式化后的项目编号
 */
export function getProjectDisplayName(projectId, projects) {
  if (!projectId) return '未分配项目'
  
  const project = projects.find(p => p.id === projectId)
  if (!project) return '未知项目'
  
  return formatProjectCodeForDisplay(project.project_code)
}