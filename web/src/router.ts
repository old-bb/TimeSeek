import { createRouter, createWebHistory } from 'vue-router'
import LibraryView from './views/LibraryView.vue'
import WatchView from './views/WatchView.vue'
import ExperimentsView from './views/ExperimentsView.vue'
import HandoutView from './views/HandoutView.vue'
import AssistantView from './views/AssistantView.vue'
import NotFoundView from './views/NotFoundView.vue'

/**
 * 使用 history 路由：/、/watch/:id、/experiments。
 * 生产环境由 FastAPI 托管 dist，未知的非 /api 路径回退 index.html，因此直接刷新 /watch/{id} 也可用。
 */
const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'library',
      component: LibraryView,
      meta: { title: '视频库' },
    },
    {
      path: '/watch/:id',
      name: 'watch',
      component: WatchView,
      props: true,
      meta: { title: '证据工作台' },
    },
    {
      path: '/handout/:id',
      name: 'handout',
      component: HandoutView,
      props: true,
      meta: { title: '配套讲义' },
    },
    {
      path: '/assistant',
      name: 'assistant',
      component: AssistantView,
      meta: { title: 'AI 助教 · 多智能体评议' },
    },
    {
      path: '/experiments',
      name: 'experiments',
      component: ExperimentsView,
      meta: { title: '实验报告' },
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: NotFoundView,
      meta: { title: '页面不存在' },
    },
  ],
  scrollBehavior(_to, _from, savedPosition) {
    return savedPosition ?? { top: 0 }
  },
})

const BRAND = 'TimeSeek 知识时光机'

router.afterEach((to) => {
  const title = typeof to.meta?.title === 'string' ? to.meta.title : ''
  document.title = title ? `${title} · ${BRAND}` : BRAND
})

export default router
