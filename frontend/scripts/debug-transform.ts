import { createTechTreeV3Client } from '../src/tech-tree-v3/data/client'
import { createTechTreeV3Store, hydrateStoreWithDataset } from '../src/tech-tree-v3/store'

const API_BASE = process.env.VITE_TECH_TREE_API_BASE || 'http://localhost:8002/api/v1/tech-tree'
const client = createTechTreeV3Client({ baseUrl: API_BASE, workspaceId: 1 })

async function run() {
  const dataset = await client.loadDataset()
  const store = createTechTreeV3Store()
  hydrateStoreWithDataset(store, dataset)
  const state = store.getState()
  console.log('transform', state.transform)
  console.log('first node position', state.nodes[0]?.position)
}

run().catch((error) => {
  console.error('debug error', error)
  process.exit(1)
})
