<script setup lang="ts">
import CodingWorkspace from './CodingWorkspace.vue'
</script>
<template>
  <div class="space-y-4">
    <div class="page-header">
      <div>
        <h1 class="page-title">云端 IDE</h1>
        <p class="page-subtitle">在浏览器里编写和运行代码，支持 C / C++ / Python / Java</p>
      </div>
      <a href="/learn" class="learning-text-link text-sm">去题库练习</a>
    </div>
    <CodingWorkspace />
  </div>
</template>
