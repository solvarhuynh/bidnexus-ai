import { z } from 'zod'

// Set this before creating schemas so Zod skips its eval probe under strict CSP.
z.config({ jitless: true })

export { z }
