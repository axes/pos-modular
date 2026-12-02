// Datos 100 % ficticios. Ningún producto corresponde a un artículo real.
export const CATEGORIES = [
  { id: 'estrategia', name: 'Estrategia', icon: 'Swords', tint: '#dce6f4', ink: '#1b3a66' },
  { id: 'familiares', name: 'Familiares', icon: 'Users', tint: '#d9f0ec', ink: '#0f5f55' },
  { id: 'cartas', name: 'Cartas', icon: 'Layers', tint: '#e8e1f6', ink: '#4b2f85' },
  { id: 'infantil', name: 'Infantil', icon: 'Shapes', tint: '#fcebcb', ink: '#8a5a06' },
  { id: 'accesorios', name: 'Accesorios', icon: 'Dices', tint: '#e2e8f0', ink: '#334155' },
]

// availability: 'disponible' | 'pocas' | 'agotado'
export const PRODUCTS = [
  { id: 'P01', sku: 'JM-1001', name: 'Aventureros del Valle', category: 'estrategia', price: 34990, availability: 'disponible', icon: 'Castle' },
  { id: 'P02', sku: 'JM-1002', name: 'Ruta de Mercaderes', category: 'estrategia', price: 29990, availability: 'disponible', icon: 'Map' },
  { id: 'P03', sku: 'JM-1003', name: 'Torres de Bruma', category: 'estrategia', price: 44990, availability: 'disponible', icon: 'Shield' },
  { id: 'P04', sku: 'JM-1004', name: 'Colonia Orbital', category: 'estrategia', price: 39990, availability: 'pocas', icon: 'Rocket' },
  { id: 'P05', sku: 'JM-2001', name: 'Carrera de Tortugas', category: 'familiares', price: 19990, availability: 'disponible', icon: 'Flag' },
  { id: 'P06', sku: 'JM-2002', name: 'Picnic de Monstruos', category: 'familiares', price: 24990, availability: 'disponible', icon: 'Ghost' },
  { id: 'P07', sku: 'JM-2003', name: 'Laberinto Mágico', category: 'familiares', price: 27990, availability: 'pocas', icon: 'Sparkles' },
  { id: 'P08', sku: 'JM-3001', name: 'Duelo de Cartas Quimera', category: 'cartas', price: 12990, availability: 'disponible', icon: 'Layers' },
  { id: 'P09', sku: 'JM-3002', name: 'Reino de Naipes', category: 'cartas', price: 8990, availability: 'agotado', icon: 'Crown' },
  { id: 'P10', sku: 'JM-4001', name: 'Mi Primer Memorice', category: 'infantil', price: 11990, availability: 'disponible', icon: 'Shapes' },
  { id: 'P11', sku: 'JM-4002', name: 'Bloques Animales', category: 'infantil', price: 15990, availability: 'disponible', icon: 'Blocks' },
  { id: 'P12', sku: 'JM-4003', name: 'Puzzle Bosque 60 piezas', category: 'infantil', price: 13990, availability: 'disponible', icon: 'Puzzle' },
  { id: 'P13', sku: 'JM-5001', name: 'Fundas para cartas (100 u.)', category: 'accesorios', price: 3990, availability: 'disponible', icon: 'Archive' },
  { id: 'P14', sku: 'JM-5002', name: 'Set de dados poliédricos', category: 'accesorios', price: 6990, availability: 'disponible', icon: 'Dices' },
  { id: 'P15', sku: 'JM-5003', name: 'Tapete de juego 60×60', category: 'accesorios', price: 14990, availability: 'pocas', icon: 'Square' },
  { id: 'P16', sku: 'JM-5004', name: 'Organizador de fichas', category: 'accesorios', price: 9990, availability: 'disponible', icon: 'Box' },
]

export const PRODUCTS_BY_ID = Object.fromEntries(PRODUCTS.map((p) => [p.id, p]))
export const CATEGORY_BY_ID = Object.fromEntries(CATEGORIES.map((c) => [c.id, c]))

export const AVAILABILITY = {
  disponible: { label: 'Disponible', tone: 'success' },
  pocas: { label: 'Pocas unidades', tone: 'warn' },
  agotado: { label: 'Agotado', tone: 'danger' },
}

// Carro precargado solo para capturas de pantalla (?view=...).
export const DEMO_CART = [['P01', 1], ['P14', 2], ['P08', 1], ['P13', 1]]
