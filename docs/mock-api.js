const DEMO_PRODUCTS = Object.freeze([{"id": "nb-01", "name": "Studio Notebook", "category": "Stationery", "price": 249, "stock": 10, "color": "sand", "description": "A ruled notebook for everyday ideas."}, {"id": "bt-02", "name": "Everyday Bottle", "category": "Lifestyle", "price": 699, "stock": 5, "color": "sage", "description": "A reusable 500 ml insulated bottle."}, {"id": "hp-03", "name": "Focus Headphones", "category": "Tech", "price": 1499, "stock": 3, "color": "slate", "description": "Comfortable wireless headphones."}, {"id": "bg-04", "name": "Canvas Carryall", "category": "Lifestyle", "price": 499, "stock": 8, "color": "peach", "description": "A simple, sturdy everyday tote."}, {"id": "ms-05", "name": "Wireless Mouse", "category": "Tech", "price": 899, "stock": 0, "color": "lavender", "description": "Compact, quiet-click wireless mouse."}, {"id": "pn-06", "name": "Fineliner Set", "category": "Stationery", "price": 349, "stock": 12, "color": "sky", "description": "Six precision pens for notes and sketches."}]);

/* Static Pages adapter. This is deliberately a teaching simulation, not authentication. */
const demoSessions = new Set();
const demoResponse = (status, payload) => ({status, ok: status >= 200 && status < 300, json: async () => JSON.parse(JSON.stringify(payload))});
async function mockFetch(path, options = {}) {
  const {method="GET", headers={}, body="{}"} = options;
  if (method === "GET" && path === "/api/products") return demoResponse(200, {products: DEMO_PRODUCTS});
  if (method === "GET" && path === "/api/health") return demoResponse(200, {status:"ok"});
  let data;
  try { data=JSON.parse(body); if (!data || Array.isArray(data) || typeof data !== "object") throw Error(); }
  catch { return demoResponse(400,{error:"Invalid JSON"}); }
  if (method !== "POST") return demoResponse(404,{error:"Endpoint not found"});
  if (path === "/api/login") {
    if (data.email !== "tester@example.com" || data.password !== "TestPass123!") return demoResponse(401,{error:"Invalid email or password."});
    const token = "demo-"+Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,"0")).join("");
    demoSessions.add(token);
    return demoResponse(200,{token,name:"Demo Tester"});
  }
  const session=(headers.Authorization || "").replace(/^Bearer /,"");
  if (path === "/api/logout") {
    if (!demoSessions.delete(session)) return demoResponse(401,{error:"No active session."});
    return demoResponse(200,{message:"Signed out"});
  }
  if (path !== "/api/checkout") return demoResponse(404,{error:"Endpoint not found"});
  if (!demoSessions.has(session)) return demoResponse(401,{error:"Please sign in before checking out."});
  if (!["name","email","address"].every(k=>typeof data[k]==="string" && data[k].trim())) return demoResponse(400,{error:"Name, email and delivery address are required."});
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(data.email)) return demoResponse(400,{error:"Enter a valid email address."});
  if (!Array.isArray(data.items) || !data.items.length) return demoResponse(400,{error:"Your cart is empty."});
  const seen = new Set(); let total=0;
  for (const item of data.items) {
    if (!item || typeof item !== "object" || Array.isArray(item)) return demoResponse(400,{error:"Invalid cart item."});
    const product=DEMO_PRODUCTS.find(p=>p.id===item.id), qty=item.quantity;
    if (!product || seen.has(item.id) || !Number.isInteger(qty) || qty < 1 || qty > product.stock) return demoResponse(400,{error:"Invalid product or quantity."});
    seen.add(item.id);total+=product.price*qty;
  }
  const orderId="QA-"+Array.from(crypto.getRandomValues(new Uint8Array(3)),b=>b.toString(16).padStart(2,"0")).join("").toUpperCase();
  return demoResponse(201,{orderId,total,currency:"INR"});
}
