// 装箱方案编辑页面打开问题诊断脚本
// 在浏览器开发者工具控制台中运行此脚本

(function() {
    console.log('🔍 开始诊断装箱方案编辑页面打开问题...');
    
    // 1. 检查基础环境
    function checkBasicEnvironment() {
        console.log('\n📋 1. 基础环境检查:');
        
        const checks = {
            'window.open': typeof window.open === 'function',
            'Vue Router': !!window.__VUE_ROUTER__,
            'Current URL': window.location.href,
            'User Agent': navigator.userAgent.substring(0, 50) + '...',
            'Local Storage': !!window.localStorage,
            'Session Storage': !!window.sessionStorage
        };
        
        Object.entries(checks).forEach(([key, value]) => {
            console.log(`  ${value ? '✅' : '❌'} ${key}: ${value}`);
        });
    }
    
    // 2. 测试window.open功能
    function testWindowOpen() {
        console.log('\n🚀 2. window.open功能测试:');
        
        try {
            // 测试基础弹出窗口
            const testWindow = window.open('about:blank', '_blank', 'width=100,height=100');
            if (testWindow) {
                console.log('  ✅ window.open基础功能正常');
                testWindow.close();
            } else {
                console.log('  ❌ window.open被浏览器阻止');
                console.log('  💡 解决方案: 请在浏览器中允许弹出窗口');
            }
        } catch (error) {
            console.error('  ❌ window.open异常:', error.message);
        }
    }
    
    // 3. 模拟openPlanEditorPage函数
    function testOpenPlanEditorPage(testId = 1) {
        console.log(`\n📝 3. 模拟openPlanEditorPage(${testId}):`);
        
        try {
            const url = `/packing-plans/${testId}/edit`;
            console.log(`  尝试打开URL: ${url}`);
            
            const newWindow = window.open(url, '_blank');
            if (newWindow) {
                console.log('  ✅ 页面打开成功');
                
                // 检查页面是否加载
                setTimeout(() => {
                    try {
                        if (newWindow.closed) {
                            console.log('  ⚠️  新窗口已关闭');
                        } else {
                            console.log('  📄 新窗口仍然打开，检查是否加载内容...');
                            console.log(`  新窗口URL: ${newWindow.location.href}`);
                        }
                    } catch (e) {
                        console.log('  ⚠️  无法访问新窗口内容（可能是跨域限制）');
                    }
                }, 2000);
                
            } else {
                console.log('  ❌ 页面打开失败 - 可能被浏览器阻止');
            }
        } catch (error) {
            console.error('  ❌ 打开页面异常:', error.message);
        }
    }
    
    // 4. 检查路由配置
    function checkRouteConfiguration() {
        console.log('\n🗺️  4. 路由配置检查:');
        
        try {
            // 检查Vue Router实例
            if (window.$router || window.__VUE_ROUTER__) {
                console.log('  ✅ Vue Router实例存在');
                
                // 尝试获取路由信息
                const router = window.$router || window.__VUE_ROUTER__;
                if (router && router.getRoutes) {
                    const routes = router.getRoutes();
                    const editRoute = routes.find(route => 
                        route.path.includes('packing-plans') && 
                        route.path.includes('edit')
                    );
                    
                    if (editRoute) {
                        console.log('  ✅ 找到编辑路由:', editRoute.path);
                        console.log('  路由组件:', editRoute.component?.name || '未知');
                    } else {
                        console.log('  ❌ 未找到编辑路由');
                    }
                } else {
                    console.log('  ⚠️  无法获取路由列表');
                }
            } else {
                console.log('  ❌ Vue Router实例不存在');
            }
        } catch (error) {
            console.error('  ❌ 路由检查异常:', error.message);
        }
    }
    
    // 5. 检查API可用性
    async function checkAPIAvailability() {
        console.log('\n🌐 5. API可用性检查:');
        
        try {
            const response = await fetch('/api/packing-plans', {
                method: 'GET',
                headers: {
                    'Authorization': `Bearer ${localStorage.getItem('token') || 'no-token'}`
                }
            });
            
            console.log(`  API响应状态: ${response.status}`);
            
            if (response.ok) {
                console.log('  ✅ API可访问');
                const data = await response.json();
                console.log(`  返回数据长度: ${JSON.stringify(data).length}`);
            } else {
                console.log(`  ⚠️  API响应异常: ${response.status} ${response.statusText}`);
            }
        } catch (error) {
            console.error('  ❌ API访问失败:', error.message);
        }
    }
    
    // 6. 检查控制台错误
    function checkConsoleErrors() {
        console.log('\n🚨 6. 控制台错误监控:');
        
        // 保存原始console.error
        const originalError = console.error;
        const errors = [];
        
        // 重写console.error来捕获错误
        console.error = function(...args) {
            errors.push(args.join(' '));
            originalError.apply(console, args);
        };
        
        console.log('  开始监控控制台错误（10秒）...');
        
        setTimeout(() => {
            console.error = originalError; // 恢复原始函数
            
            if (errors.length > 0) {
                console.log(`  ❌ 发现 ${errors.length} 个错误:`);
                errors.forEach((error, index) => {
                    console.log(`    ${index + 1}. ${error}`);
                });
            } else {
                console.log('  ✅ 未发现控制台错误');
            }
        }, 10000);
    }
    
    // 7. 提供解决方案建议
    function provideSolutions() {
        console.log('\n💡 7. 可能的解决方案:');
        
        const solutions = [
            '检查浏览器弹出窗口设置，确保允许弹出窗口',
            '检查浏览器扩展程序是否阻止了弹出窗口',
            '确认路由配置正确，PlanEditor组件存在',
            '检查网络连接，确保API可访问',
            '检查认证状态，确保用户已登录',
            '查看浏览器开发者工具的Network和Console标签页',
            '尝试直接在地址栏输入编辑页面URL进行测试',
            '检查Vue.js和Vue Router版本兼容性'
        ];
        
        solutions.forEach((solution, index) => {
            console.log(`  ${index + 1}. ${solution}`);
        });
    }
    
    // 执行所有检查
    async function runAllChecks() {
        checkBasicEnvironment();
        testWindowOpen();
        testOpenPlanEditorPage();
        checkRouteConfiguration();
        await checkAPIAvailability();
        checkConsoleErrors();
        provideSolutions();
        
        console.log('\n🎉 诊断完成！请查看上述结果并根据建议进行修复。');
        console.log('\n📞 如需进一步测试，可调用以下函数:');
        console.log('  - testOpenPlanEditorPage(id) // 测试打开指定ID的编辑页面'); 
        console.log('  - window.open("/packing-plans/1/edit", "_blank") // 直接测试打开');
    }
    
    // 将测试函数暴露到全局
    window.testOpenPlanEditorPage = testOpenPlanEditorPage;
    
    // 运行所有检查
    runAllChecks();
    
})();