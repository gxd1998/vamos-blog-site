import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  scrollBehavior(to, _from, savedPosition) {
    if (savedPosition) return savedPosition
    if (to.hash) return { el: to.hash, behavior: 'smooth' }
    return { top: 0 }
  },
  routes: [
    {
      path: '/',
      name: 'Home',
      component: () => import('@/views/HomeView.vue'),
      meta: { title: '一方隅 · 卷首' },
    },
    {
      path: '/article/:id(\\d+)',
      name: 'ArticleDetail',
      component: () => import('@/views/ArticleDetailView.vue'),
      meta: { title: '文稿阅读 · 一方隅' },
    },
    {
      path: '/docs/:id(\\d+)?',
      name: 'Docs',
      component: () => import('@/views/DocsView.vue'),
      meta: { title: '文稿目录 · 一方隅' },
    },
    {
      path: '/archive',
      name: 'Archive',
      component: () => import('@/views/ArchiveView.vue'),
      meta: { title: '编年归档 · 一方隅' },
    },
    {
      path: '/weather',
      name: 'Weather',
      component: () => import('@/views/WeatherView.vue'),
      meta: { title: '天象记 · 一方隅' },
    },
    {
      path: '/calendar',
      name: 'Calendar',
      component: () => import('@/views/CalendarView.vue'),
      meta: { title: '时令老黄历 · 一方隅' },
    },
    {
      path: '/music',
      name: 'Music',
      component: () => import('@/views/MusicView.vue'),
      meta: { title: '听雨留声机 · 一方隅' },
    },
    {
      path: '/novel',
      name: 'NovelShelf',
      component: () => import('@/views/NovelShelfView.vue'),
      meta: { title: '藏书阁 · 一方隅' },
    },
    {
      path: '/novel/book/:bookId',
      name: 'NovelDetail',
      component: () => import('@/views/NovelDetailView.vue'),
      meta: { title: '书籍目录 · 藏书阁' },
    },
    {
      path: '/novel/read/:bookId/:chapter(\\d+)?',
      name: 'NovelRead',
      component: () => import('@/views/NovelReadView.vue'),
      meta: { title: '展卷阅读 · 藏书阁' },
    },
    {
      path: '/chronicle',
      name: 'Chronicle',
      component: () => import('@/views/ChronicleView.vue'),
      meta: { title: '阅历墙 · 一方隅' },
    },
    {
      path: '/homelab',
      name: 'Homelab',
      component: () => import('@/views/HomelabView.vue'),
      meta: { title: '器物架 · 一方隅' },
    },
    {
      path: '/admin',
      name: 'Admin',
      component: () => import('@/views/AdminView.vue'),
      meta: { title: '笔墨台 · 一方隅' },
    },
    // 旧版 /blog/* 路由平滑重定向
    { path: '/blog', redirect: '/' },
    { path: '/blog/article/:id(\\d+)', redirect: to => `/article/${to.params.id}` },
    { path: '/blog/docs', redirect: '/docs' },
    { path: '/blog/docs/:id(\\d+)', redirect: to => `/docs/${to.params.id}` },
    { path: '/blog/archive', redirect: '/archive' },
    { path: '/blog/weather', redirect: '/weather' },
    { path: '/blog/calendar', redirect: '/calendar' },
    { path: '/blog/music', redirect: '/music' },
    { path: '/login', redirect: '/admin' },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.afterEach((to) => {
  if (typeof to.meta?.title === 'string') {
    document.title = to.meta.title
  }
})

export default router
