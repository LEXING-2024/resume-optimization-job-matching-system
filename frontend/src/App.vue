<script setup lang="ts">
import { computed } from 'vue';
import { useRoute } from 'vue-router';

// 获取路由实例
const route = useRoute();

// 使用 computed 确保路由变化时，菜单的高亮状态能实时响应
// 虽然直接使用 route.path 通常也可以，但 computed 更加稳健
const activeMenu = computed(() => route.path);
</script>

<template>
  <div class="app-layout">
    <!-- 顶部导航栏 -->
    <!-- 使用 router 属性开启 vue-router 模式，index 即为跳转路径 -->
    <el-menu 
      mode="horizontal" 
      :default-active="activeMenu" 
      router 
      class="nav-menu"
    >
      <div class="logo">简历优化与岗位匹配系统</div>
      <el-menu-item index="/">🎯 简历智能匹配</el-menu-item>
      <el-menu-item index="/history">📚 历史分析记录</el-menu-item>
       <el-menu-item index="/jobs">📋 岗位信息</el-menu-item>   <!-- 新增 -->

    </el-menu>
    

    <!-- 路由页面展示区域 -->
    <div class="page-container">
      <router-view></router-view>
    </div>
  </div>
</template>

<style scoped>
.app-layout {
  min-height: 100vh;
  background-color: #f2f5fa;
  font-family: 'Helvetica Neue', Helvetica, 'PingFang SC', 'Microsoft YaHei', sans-serif;
}

.nav-menu {
  display: flex;
  align-items: center;
  padding: 0 5%;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
  /* 确保菜单栏底部没有多余间隙 */
  border-bottom: none !important; 
}

.logo {
  font-size: 20px;
  font-weight: bold;
  color: #409EFF;
  margin-right: 40px;
  /* 防止 logo 被压缩 */
  white-space: nowrap;
}

.page-container {
  padding: 20px 5%;
}
</style>