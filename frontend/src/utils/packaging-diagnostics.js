/**
 * 包装设置诊断工具
 * 用于帮助用户和开发者定位包装设置API问题
 */

import { settingsApi } from '@/api/settings'
import api from '@/services/api'

export class PackagingDiagnostics {
  
  /**
   * 执行完整的包装设置诊断
   */
  static async runFullDiagnostics() {
    console.group('🔧 包装设置完整诊断开始')
    const results = {
      timestamp: new Date().toISOString(),
      apiBaseUrl: api.defaults.baseURL,
      userAgent: navigator.userAgent,
      tests: {}
    }
    
    try {
      // 1. 基础API连通性测试
      results.tests.basicConnectivity = await this.testBasicConnectivity()
      
      // 2. 通用settings API测试
      results.tests.settingsApi = await this.testSettingsApi()
      
      // 3. 包装方式API测试
      results.tests.packagingMethods = await this.testPackagingMethodsApi()
      
      // 4. 包装供方API测试
      results.tests.packagingSuppliers = await this.testPackagingSuppliersApi()
      
      // 5. 数据库enum值检测
      results.tests.enumValues = await this.detectEnumValues()
      
      // 6. 后端日志分析建议
      results.recommendations = this.generateRecommendations(results.tests)
      
      console.log('📋 诊断结果摘要:', this.generateSummary(results))
      console.groupEnd()
      
      return results
    } catch (error) {
      console.error('诊断过程出错:', error)
      results.error = error.message
      console.groupEnd()
      return results
    }
  }
  
  /**
   * 测试基础API连通性
   */
  static async testBasicConnectivity() {
    console.log('🔌 测试基础API连通性...')
    try {
      const response = await api.get('/health')
      return {
        success: true,
        status: response.status,
        responseTime: response.headers['x-response-time'] || 'unknown'
      }
    } catch (error) {
      // 尝试其他端点
      try {
        const response = await api.get('/settings')
        return {
          success: true,
          status: response.status,
          note: '健康检查端点不可用，但settings端点可用'
        }
      } catch (settingsError) {
        return {
          success: false,
          error: settingsError.response?.status || settingsError.message,
          details: settingsError.response?.data
        }
      }
    }
  }
  
  /**
   * 测试通用settings API
   */
  static async testSettingsApi() {
    console.log('⚙️ 测试通用settings API...')
    const tests = []
    
    // 测试不带参数的调用
    try {
      const response = await api.get('/settings')
      tests.push({
        test: 'GET /settings (no params)',
        success: true,
        status: response.status,
        dataCount: response.data?.length || 0
      })
    } catch (error) {
      tests.push({
        test: 'GET /settings (no params)',
        success: false,
        status: error.response?.status,
        error: error.response?.data?.detail || error.message
      })
    }
    
    // 测试已知有效的setting_type
    const knownTypes = ['CONTAINER_SORT_RULE', 'CONTAINER_CODE_RULE', 'SYSTEM_CONFIG']
    for (const type of knownTypes) {
      try {
        const response = await api.get('/settings', {
          params: { setting_type: type }
        })
        tests.push({
          test: `GET /settings?setting_type=${type}`,
          success: true,
          status: response.status,
          dataCount: response.data?.length || 0
        })
        break // 找到一个有效的就停止
      } catch (error) {
        tests.push({
          test: `GET /settings?setting_type=${type}`,
          success: false,
          status: error.response?.status,
          error: error.response?.data?.detail || error.message
        })
      }
    }
    
    return tests
  }
  
  /**
   * 测试包装方式API
   */
  static async testPackagingMethodsApi() {
    console.log('📦 测试包装方式API...')
    const tests = []
    
    const formats = ['packaging_method', 'PACKAGING_METHOD', 'PackagingMethod']
    
    for (const format of formats) {
      try {
        const response = await api.get('/settings', {
          params: { setting_type: format }
        })
        tests.push({
          format,
          success: true,
          status: response.status,
          dataCount: response.data?.length || 0,
          sampleData: response.data?.slice(0, 1)
        })
      } catch (error) {
        tests.push({
          format,
          success: false,
          status: error.response?.status,
          error: error.response?.data?.detail || error.message,
          fullError: error.response?.data
        })
      }
    }
    
    return tests
  }
  
  /**
   * 测试包装供方API
   */
  static async testPackagingSuppliersApi() {
    console.log('🏢 测试包装供方API...')
    const tests = []
    
    const formats = ['packaging_supplier', 'PACKAGING_SUPPLIER', 'PackagingSupplier']
    
    for (const format of formats) {
      try {
        const response = await api.get('/settings', {
          params: { setting_type: format }
        })
        tests.push({
          format,
          success: true,
          status: response.status,
          dataCount: response.data?.length || 0,
          sampleData: response.data?.slice(0, 1)
        })
      } catch (error) {
        tests.push({
          format,
          success: false,
          status: error.response?.status,
          error: error.response?.data?.detail || error.message,
          fullError: error.response?.data
        })
      }
    }
    
    return tests
  }
  
  /**
   * 检测enum值
   */
  static async detectEnumValues() {
    console.log('🔍 检测数据库enum值...')
    
    try {
      // 尝试获取所有settings来分析可能的enum值
      const response = await api.get('/settings')
      const allSettings = response.data || []
      
      const enumValues = [...new Set(allSettings.map(item => item.setting_type))].filter(Boolean)
      
      return {
        success: true,
        detectedEnumValues: enumValues,
        totalSettingsCount: allSettings.length,
        packagingRelated: enumValues.filter(v => 
          v && v.toLowerCase().includes('packaging')
        )
      }
    } catch (error) {
      return {
        success: false,
        error: error.response?.data?.detail || error.message
      }
    }
  }
  
  /**
   * 生成建议
   */
  static generateRecommendations(tests) {
    const recommendations = []
    
    // 检查基础连通性
    if (!tests.basicConnectivity?.success) {
      recommendations.push({
        priority: 'HIGH',
        issue: '基础API连通性失败',
        suggestion: '检查后端服务是否运行，网络连接是否正常'
      })
    }
    
    // 检查包装设置API
    const packagingMethodsSuccess = tests.packagingMethods?.some(t => t.success)
    const packagingSuppliersSuccess = tests.packagingSuppliers?.some(t => t.success)
    
    if (!packagingMethodsSuccess && !packagingSuppliersSuccess) {
      recommendations.push({
        priority: 'HIGH',
        issue: '所有包装设置API调用都失败',
        suggestion: '检查数据库enum定义，确认settings表的setting_type字段enum值是否包含packaging相关值'
      })
    }
    
    // 检查enum值
    if (tests.enumValues?.success && tests.enumValues?.packagingRelated?.length === 0) {
      recommendations.push({
        priority: 'MEDIUM',
        issue: '数据库中没有检测到包装相关的enum值',
        suggestion: '运行数据库迁移脚本或手动添加packaging_method和packaging_supplier到enum中'
      })
    }
    
    return recommendations
  }
  
  /**
   * 生成摘要
   */
  static generateSummary(results) {
    const summary = {
      overallStatus: 'unknown',
      successfulTests: 0,
      totalTests: 0,
      mainIssues: []
    }
    
    // 计算测试统计
    Object.values(results.tests).forEach(testGroup => {
      if (Array.isArray(testGroup)) {
        summary.totalTests += testGroup.length
        summary.successfulTests += testGroup.filter(t => t.success).length
      } else if (testGroup && typeof testGroup === 'object') {
        summary.totalTests += 1
        if (testGroup.success) summary.successfulTests += 1
      }
    })
    
    // 判断整体状态
    if (summary.successfulTests === 0) {
      summary.overallStatus = 'CRITICAL'
    } else if (summary.successfulTests < summary.totalTests / 2) {
      summary.overallStatus = 'WARNING'
    } else {
      summary.overallStatus = 'OK'
    }
    
    return summary
  }
  
  /**
   * 导出诊断报告
   */
  static exportDiagnosticsReport(results) {
    const report = {
      title: '包装设置API诊断报告',
      timestamp: results.timestamp,
      summary: this.generateSummary(results),
      details: results,
      userInfo: {
        userAgent: navigator.userAgent,
        url: window.location.href,
        viewport: `${window.innerWidth}x${window.innerHeight}`
      }
    }
    
    const reportText = JSON.stringify(report, null, 2)
    
    // 创建下载链接
    const blob = new Blob([reportText], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `packaging-diagnostics-${new Date().toISOString().slice(0, 19)}.json`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
    
    return report
  }
}

// 便捷的全局函数
window.runPackagingDiagnostics = () => {
  PackagingDiagnostics.runFullDiagnostics().then(results => {
    console.log('💾 点击这里下载诊断报告:')
    console.log('%c下载诊断报告', 'background: #007bff; color: white; padding: 5px 10px; border-radius: 3px; cursor: pointer;')
    
    // 创建一个全局函数来下载报告
    window.downloadPackagingReport = () => {
      PackagingDiagnostics.exportDiagnosticsReport(results)
    }
    
    return results
  })
}

export default PackagingDiagnostics