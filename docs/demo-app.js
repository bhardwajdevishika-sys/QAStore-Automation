const $ = (id) => document.getElementById(id);
let products = [], cart = {}, token = null;
const icons = {"nb-01":"📓","bt-02":"🧴","hp-03":"🎧","bg-04":"👜","ms-05":"🖱️","pn-06":"🖊️"};
const money = n => new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:0}).format(n);
const byId = id => products.find(p=>p.id===id);
const total = () => Object.entries(cart).reduce((sum,[id,qty])=>sum+byId(id).price*qty,0);
const open = id => $(id).showModal();
const close = id => $(id).close();
function toast(message){$("toast").textContent=message;$("toast").hidden=false;clearTimeout(toast.timer);toast.timer=setTimeout(()=>$("toast").hidden=true,2300);}
function render(){
  const query=$("search").value.trim().toLowerCase(),category=$("category").value;
  const list=products.filter(p=>p.name.toLowerCase().includes(query)&&(category==="All"||p.category===category));
  if($("sort").value==="price-asc") list.sort((a,b)=>a.price-b.price);
  if($("sort").value==="price-desc") list.sort((a,b)=>b.price-a.price);
  $("results-count").textContent=list.length+" product"+(list.length===1?"":"s");
  $("products").innerHTML=list.length?list.map(p=>`<article class="product" data-product-id="${p.id}"><div class="product-art ${p.color}" aria-hidden="true">${icons[p.id]}</div><span class="category">${p.category}</span><h3>${p.name}</h3><p>${p.description}</p><div class="stock">${p.stock ? p.stock+" in stock":"Out of stock"}</div><div class="product-bottom"><span class="price" data-price="${p.price}">${money(p.price)}</span><button class="primary add" data-id="${p.id}" ${!p.stock||((cart[p.id]||0)>=p.stock)?"disabled":""} aria-label="Add ${p.name} to cart">Add to cart</button></div></article>`).join(""):'<p class="empty">No products match your search.</p>';
  $("cart-count").textContent=Object.values(cart).reduce((a,b)=>a+b,0);
  $("cart-total").textContent=money(total());
  $("checkout-total").textContent=money(total());
  $("checkout-open").disabled=Object.keys(cart).length===0;
  $("cart-items").innerHTML=Object.keys(cart).length ? Object.entries(cart).map(([id,qty])=>{const p=byId(id);return `<div class="cart-item" data-cart-id="${id}"><div><strong>${p.name}</strong><div class="muted">${money(p.price*qty)}</div></div><div class="cart-controls"><button data-action="minus" data-id="${id}" aria-label="Decrease ${p.name}">−</button><span data-quantity>${qty}</span><button data-action="plus" data-id="${id}" aria-label="Increase ${p.name}" ${qty>=p.stock?"disabled":""}>+</button><button class="remove" data-action="remove" data-id="${id}" aria-label="Remove ${p.name}">Remove</button></div></div>`}).join("") : '<p class="muted">Your bag is empty.</p>';
}
$("products").addEventListener("click",e=>{const button=e.target.closest(".add");if(!button)return;const id=button.dataset.id;const p=byId(id);if(cart[id]>=p.stock)return;cart[id]=(cart[id]||0)+1;render();toast(p.name+" added to your bag.");});
$("cart-items").addEventListener("click",e=>{const b=e.target.closest("button[data-action]");if(!b)return;const p=byId(b.dataset.id),id=p.id;if(b.dataset.action==="plus"&&cart[id]<p.stock)cart[id]++;if(b.dataset.action==="minus")cart[id]--;if(b.dataset.action==="remove"||cart[id]<=0)delete cart[id];render();});
for (const id of ["search","category","sort"]) $(id).addEventListener(id==="search"?"input":"change",render);
document.addEventListener("click",e=>{const b=e.target.closest("[data-close]");if(b)close(b.dataset.close);});
$("login-toggle").addEventListener("click",async()=>{ if(token){try{await request("/api/logout",{});token=null;$("user-name").textContent="";$("login-toggle").textContent="Sign in";toast("Signed out.");}catch(err){toast(err.message);}}else open("login-dialog"); });
$("cart-toggle").addEventListener("click",()=>{ $("cart-message").textContent="";open("cart-dialog"); });
$("checkout-open").addEventListener("click",()=>{if(!token){$("cart-message").textContent="Please sign in before checking out.";return;}close("cart-dialog");open("checkout-dialog");});
async function request(path,body){const res=await mockFetch(path,{method:"POST",headers:{"Content-Type":"application/json",...(token?{"Authorization":"Bearer "+token}:{})},body:JSON.stringify(body)});const data=await res.json();if(!res.ok)throw Error(data.error);return data;}
$("login-form").addEventListener("submit",async e=>{e.preventDefault();$("login-error").textContent="";try{const data=await request("/api/login",{email:$("login-email").value,password:$("login-password").value});token=data.token;$("user-name").textContent=data.name;$("login-toggle").textContent="Sign out";$("login-form").reset();close("login-dialog");toast("Signed in successfully.");}catch(err){$("login-error").textContent=err.message;}});
$("checkout-form").addEventListener("submit",async e=>{e.preventDefault();$("checkout-error").textContent="";const submit=e.submitter;submit.disabled=true;try{const data=await request("/api/checkout",{name:$("customer-name").value,email:$("customer-email").value,address:$("customer-address").value,items:Object.entries(cart).map(([id,quantity])=>({id,quantity}))});cart={};render();$("checkout-form").reset();close("checkout-dialog");$("order-summary").textContent=data.orderId+" · "+money(data.total)+" · Test order placed successfully.";open("success-dialog");}catch(err){$("checkout-error").textContent=err.message;}finally{submit.disabled=false;}});
(async()=>{try{let res=await mockFetch("/api/products");products=(await res.json()).products;render();}catch{ $("products").textContent="Unable to load products. Please refresh."; }})();
