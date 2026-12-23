import { z } from './validation'

const healthSchema = z.object({ status: z.literal('ok') })
const readinessSchema = z.discriminatedUnion('status', [
  z.object({ status: z.literal('ready'), database: z.literal('ok') }),
  z.object({
    status: z.literal('not_ready'),
    database: z.enum(['not_configured', 'unavailable']),
  }),
])

export async function fetchHealth(signal: AbortSignal) {
  const response = await fetch('/health', { signal, cache: 'no-store' })
  if (!response.ok) throw new Error('Health check failed')
  return healthSchema.parse(await response.json())
}

export async function fetchReadiness(signal: AbortSignal) {
  const response = await fetch('/ready', { signal, cache: 'no-store' })
  if (![200, 503].includes(response.status)) throw new Error('Readiness check failed')
  const result = readinessSchema.parse(await response.json())
  if ((response.status === 200) !== (result.status === 'ready')) {
    throw new Error('Readiness status does not match the response')
  }
  return result
}
