import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { LazyMotion, MotionConfig } from 'motion/react'
import { createRoot } from 'react-dom/client'
import { App } from './App'
import './styles.css'

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
const root = document.getElementById('root')
if (!root) throw new Error('Missing root element')
const loadMotionFeatures = () => import('./motion-features').then(module => module.default)

createRoot(root).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <MotionConfig reducedMotion="user">
        <LazyMotion features={loadMotionFeatures} strict><App /></LazyMotion>
      </MotionConfig>
    </QueryClientProvider>
  </StrictMode>,
)
