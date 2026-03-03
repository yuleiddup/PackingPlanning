/**
 * Excel文件解析服务
 * 使用 SheetJS (xlsx) 库解析Excel文件
 */

import * as XLSX from 'xlsx'

/**
 * 读取Excel文件并转换为JSON数据
 * @param {File} file - Excel文件对象
 * @returns {Promise<Object>} - { sheets, data, columns }
 */
export async function parseExcelFile(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()

    reader.onload = (e) => {
      try {
        const data = new Uint8Array(e.target.result)
        const workbook = XLSX.read(data, { type: 'array' })

        // 获取所有工作表名称
        const sheets = workbook.SheetNames

        // 解析第一个工作表
        const firstSheetName = sheets[0]
        const worksheet = workbook.Sheets[firstSheetName]

        // 转换为JSON数据（带表头）
        const jsonData = XLSX.utils.sheet_to_json(worksheet, {
          header: 1, // 使用数组而非对象，便于获取原始列名
          raw: false, // 转换为字符串而非保留原始类型
          defval: '' // 空单元格默认值
        })

        if (jsonData.length === 0) {
          reject(new Error('Excel文件为空'))
          return
        }

        // 第一行为列名
        const columns = jsonData[0].map(col => String(col || '').trim())

        // 剩余行为数据，转换为对象数组
        const rows = jsonData.slice(1).map((row, index) => {
          const rowData = {}
          columns.forEach((col, colIndex) => {
            rowData[col] = row[colIndex] || ''
          })
          rowData.__rowIndex = index + 2 // Excel行号（从2开始）
          return rowData
        })

        // 过滤空行
        const validRows = rows.filter(row => {
          return Object.values(row).some(val => val !== '' && val !== undefined)
        })

        resolve({
          sheets,
          columns,
          data: validRows,
          totalRows: validRows.length
        })
      } catch (error) {
        reject(new Error(`Excel解析失败: ${error.message}`))
      }
    }

    reader.onerror = () => {
      reject(new Error('文件读取失败'))
    }

    reader.readAsArrayBuffer(file)
  })
}

/**
 * 获取Excel文件的示例数据（前5行）
 * @param {File} file - Excel文件对象
 * @returns {Promise<Array>} - 示例数据数组
 */
export async function getExcelSampleData(file, maxRows = 5) {
  const { data } = await parseExcelFile(file)
  return data.slice(0, maxRows)
}

/**
 * 验证Excel文件格式
 * @param {File} file - 文件对象
 * @returns {Object} - { valid, message }
 */
export function validateExcelFile(file) {
  // 检查文件是否存在
  if (!file) {
    return { valid: false, message: '请选择文件' }
  }

  // 检查文件大小（最大10MB）
  const maxSize = 10 * 1024 * 1024
  if (file.size > maxSize) {
    return { valid: false, message: '文件大小超过10MB限制' }
  }

  // 检查文件扩展名
  const validExtensions = ['.xlsx', '.xls', '.csv']
  const fileName = file.name.toLowerCase()
  const isValidExtension = validExtensions.some(ext => fileName.endsWith(ext))

  if (!isValidExtension) {
    return { valid: false, message: '只支持 .xlsx, .xls, .csv 格式' }
  }

  return { valid: true, message: '' }
}

/**
 * 检测Excel文件的编码
 * @param {File} file - 文件对象
 * @returns {Promise<String>} - 编码类型
 */
export async function detectExcelEncoding(file) {
  // SheetJS会自动处理编码，此函数用于未来扩展
  return 'UTF-8'
}

/**
 * 导出数据到Excel文件
 * @param {Array} data - 数据数组
 * @param {String} fileName - 文件名
 * @param {Array} columns - 列定义 [{ key, label }]
 */
export function exportToExcel(data, fileName, columns) {
  // 准备表头
  const headers = columns.map(col => col.label)

  // 准备数据行
  const rows = data.map(row => {
    return columns.map(col => row[col.key] || '')
  })

  // 合并表头和数据
  const sheetData = [headers, ...rows]

  // 创建工作表
  const worksheet = XLSX.utils.aoa_to_sheet(sheetData)

  // 设置列宽
  const colWidths = columns.map(col => ({
    wch: col.width || 15
  }))
  worksheet['!cols'] = colWidths

  // 创建工作簿
  const workbook = XLSX.utils.book_new()
  XLSX.utils.book_append_sheet(workbook, worksheet, 'Sheet1')

  // 导出文件
  XLSX.writeFile(workbook, fileName)
}

/**
 * 下载Excel模板
 * @param {String} templateType - 模板类型
 * @param {String} fileName - 文件名
 */
export function downloadTemplate(templateType, fileName) {
  const templates = {
    packing_list: [
      { key: 'container_code', label: '箱号', width: 20 },
      { key: 'material_code', label: '物料编号', width: 20 },
      { key: 'material_name', label: '物料名称', width: 30 },
      { key: 'quantity', label: '数量', width: 10 },
      { key: 'unit', label: '单位', width: 10 },
      { key: 'weight', label: '重量(kg)', width: 12 },
      { key: 'remarks', label: '备注', width: 30 }
    ],
    container_list: [
      { key: 'container_code', label: '箱号', width: 20 },
      { key: 'container_name', label: '箱名称', width: 25 },
      { key: 'length', label: '长(cm)', width: 10 },
      { key: 'width', label: '宽(cm)', width: 10 },
      { key: 'height', label: '高(cm)', width: 10 },
      { key: 'net_weight', label: '净重(kg)', width: 12 },
      { key: 'gross_weight', label: '毛重(kg)', width: 12 },
      { key: 'packaging_method', label: '包装方式', width: 15 },
      { key: 'packaging_supplier', label: '包装供应商', width: 20 }
    ],
    materials_only: [
      { key: 'material_code', label: '物料编号', width: 20 },
      { key: 'material_name', label: '物料名称', width: 30 },
      { key: 'quantity', label: '数量', width: 10 },
      { key: 'unit', label: '单位', width: 10 },
      { key: 'weight', label: '重量(kg)', width: 12 },
      { key: 'dimensions', label: '尺寸', width: 15 },
      { key: 'remarks', label: '备注', width: 30 }
    ]
  }

  const columns = templates[templateType]
  if (!columns) {
    console.error('未知的模板类型:', templateType)
    return
  }

  // 创建示例数据（空行，仅表头）
  const sampleData = []

  exportToExcel(sampleData, fileName, columns)
}

/**
 * 数据类型推断
 * @param {String} value - 值
 * @returns {String} - 数据类型 (number, string, date)
 */
export function inferDataType(value) {
  if (value === '' || value === null || value === undefined) {
    return 'string'
  }

  // 数字类型
  if (!isNaN(Number(value)) && value.trim() !== '') {
    return 'number'
  }

  // 日期类型 (简单判断)
  const datePatterns = [
    /^\d{4}-\d{2}-\d{2}$/,
    /^\d{4}\/\d{2}\/\d{2}$/,
    /^\d{2}-\d{2}-\d{4}$/
  ]
  if (datePatterns.some(pattern => pattern.test(value))) {
    return 'date'
  }

  return 'string'
}

/**
 * 清理和标准化数据
 * @param {String} value - 原始值
 * @param {String} type - 数据类型
 * @returns {any} - 清理后的值
 */
export function cleanData(value, type = 'string') {
  if (value === '' || value === null || value === undefined) {
    return type === 'number' ? 0 : ''
  }

  const strValue = String(value).trim()

  if (type === 'number') {
    // 移除逗号等分隔符
    const cleaned = strValue.replace(/,/g, '')
    const num = Number(cleaned)
    return isNaN(num) ? 0 : num
  }

  if (type === 'string') {
    // 移除多余空格
    return strValue.replace(/\s+/g, ' ')
  }

  return strValue
}

export default {
  parseExcelFile,
  getExcelSampleData,
  validateExcelFile,
  detectExcelEncoding,
  exportToExcel,
  downloadTemplate,
  inferDataType,
  cleanData
}
