// LOKIRA Cart System
// Cart is stored in Django session via API calls

let cart = {}; // { productId: { name, price, quantity } }

// ── Initialize from server cart ──
function initCart() {
  if (typeof serverCart !== 'undefined') {
    Object.entries(serverCart).forEach(([pid, qty]) => {
      const card = document.querySelector(`.product-card[data-id="${pid}"]`);
      if (card && qty > 0) {
        const name = card.dataset.name;
        const price = parseFloat(card.dataset.price);
        cart[pid] = { name, price, quantity: qty };
        showQuantityControl(pid, qty);
      }
    });
    renderCart();
  }
}

function addToCart(productId, name, price) {
  const pid = String(productId);
  if (cart[pid]) {
    cart[pid].quantity += 1;
  } else {
    cart[pid] = { name, price: parseFloat(price), quantity: 1 };
  }
  showQuantityControl(pid, cart[pid].quantity);
  renderCart();
  syncCartSession();
  animateCartAdd();
}

function updateQty(productId, delta) {
  const pid = String(productId);
  if (!cart[pid]) return;
  cart[pid].quantity += delta;
  if (cart[pid].quantity <= 0) {
    delete cart[pid];
    hideQuantityControl(pid);
  } else {
    document.getElementById(`qty-val-${pid}`).textContent = cart[pid].quantity;
  }
  renderCart();
  syncCartSession();
}

function showQuantityControl(pid, qty) {
  const addBtn = document.getElementById(`add-btn-${pid}`);
  const qtyControl = document.getElementById(`qty-${pid}`);
  const qtyVal = document.getElementById(`qty-val-${pid}`);
  if (addBtn) addBtn.style.display = 'none';
  if (qtyControl) qtyControl.style.display = 'flex';
  if (qtyVal) qtyVal.textContent = qty;
}

function hideQuantityControl(pid) {
  const addBtn = document.getElementById(`add-btn-${pid}`);
  const qtyControl = document.getElementById(`qty-${pid}`);
  if (addBtn) addBtn.style.display = 'flex';
  if (qtyControl) qtyControl.style.display = 'none';
}

function renderCart() {
  const cartItemsEl = document.getElementById('cartItems');
  const cartEmptyEl = document.getElementById('cartEmpty');
  const cartFooter = document.getElementById('cartFooter');
  const cartCount = document.getElementById('cartCount');
  const cartTotal = document.getElementById('cartTotal');
  const floatingCart = document.getElementById('floatingCart');
  const floatingCount = document.getElementById('floatingCartCount');
  const floatingTotal = document.getElementById('floatingCartTotal');
  const checkoutBtn = document.getElementById('checkoutBtn');

  const items = Object.entries(cart);
  const totalQty = items.reduce((s, [, v]) => s + v.quantity, 0);
  const totalAmt = items.reduce((s, [, v]) => s + v.price * v.quantity, 0);

  if (cartCount) cartCount.textContent = totalQty;
  if (cartTotal) cartTotal.textContent = `₹${totalAmt.toFixed(2)}`;
  if (floatingCount) floatingCount.textContent = totalQty;
  if (floatingTotal) floatingTotal.textContent = `₹${totalAmt.toFixed(2)}`;

  if (items.length === 0) {
    if (cartEmptyEl) cartEmptyEl.style.display = 'block';
    if (cartFooter) cartFooter.style.display = 'none';
    if (floatingCart) floatingCart.style.display = 'none';
    // Clear cart items except empty state
    if (cartItemsEl) {
      cartItemsEl.querySelectorAll('.cart-item-row').forEach(el => el.remove());
    }
    return;
  }

  if (cartEmptyEl) cartEmptyEl.style.display = 'none';
  if (cartFooter) cartFooter.style.display = 'block';

  // Show floating button on mobile
  if (window.innerWidth <= 768 && floatingCart) {
    floatingCart.style.display = 'flex';
  }

  if (cartItemsEl) {
    cartItemsEl.querySelectorAll('.cart-item-row').forEach(el => el.remove());
    items.forEach(([pid, item]) => {
      const row = document.createElement('div');
      row.className = 'cart-item-row';
      row.innerHTML = `
        <span class="cart-item-name">${item.name}</span>
        <div class="cart-item-qty">
          <button class="qty-btn minus" onclick="updateQty(${pid}, -1)">−</button>
          <span>${item.quantity}</span>
          <button class="qty-btn plus" onclick="updateQty(${pid}, 1)">+</button>
        </div>
        <span class="cart-item-subtotal">₹${(item.price * item.quantity).toFixed(2)}</span>
      `;
      if (cartEmptyEl) {
        cartItemsEl.insertBefore(row, cartEmptyEl);
      } else {
        cartItemsEl.appendChild(row);
      }
    });
  }
}

function syncCartSession() {
  // Sync cart to Django session via a simple approach using the checkout form
  // We store it in sessionStorage for persistence within the browser tab
  sessionStorage.setItem('lokira_cart_' + SHOP_ID, JSON.stringify(cart));
}

function animateCartAdd() {
  const btn = document.createElement('div');
  btn.style.cssText = `
    position: fixed; top: 70px; right: 20px; z-index: 9999;
    background: var(--primary); color: white;
    padding: 0.5rem 1rem; border-radius: 8px; font-size: 0.85rem;
    font-weight: 600; animation: slideIn 0.3s ease;
  `;
  btn.textContent = '✓ Added to cart';
  document.body.appendChild(btn);
  setTimeout(() => btn.remove(), 1500);
}

// ── Category filter ──
document.querySelectorAll('.cat-tab').forEach(tab => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.cat-tab').forEach(t => t.classList.remove('active'));
    tab.classList.add('active');
    const cat = tab.dataset.cat;
    document.querySelectorAll('.product-card').forEach(card => {
      if (cat === 'all') {
        card.style.display = '';
      } else if (cat === 'veg') {
        card.style.display = card.dataset.veg === 'true' ? '' : 'none';
      } else if (cat === 'nonveg') {
        card.style.display = card.dataset.veg === 'false' ? '' : 'none';
      } else {
        card.style.display = card.dataset.cat === cat ? '' : 'none';
      }
    });
  });
});

// ── Cart submit: save to session ──
const checkoutBtn = document.getElementById('checkoutBtn');
if (checkoutBtn) {
  checkoutBtn.addEventListener('click', (e) => {
    e.preventDefault();
    saveCartAndRedirect();
  });
}

function saveCartAndRedirect() {
  const cartData = {};
  Object.entries(cart).forEach(([pid, item]) => {
    cartData[pid] = item.quantity;
  });

  // POST cart to Django session
  fetch('/api/cart/count/', {
    method: 'GET',
  }).then(() => {
    // Redirect to checkout with cart data as form
    const form = document.createElement('form');
    form.method = 'POST';
    form.action = `/shop/${SHOP_ID}/checkout/`;

    const csrf = document.createElement('input');
    csrf.type = 'hidden';
    csrf.name = 'csrfmiddlewaretoken';
    csrf.value = getCookie('csrftoken');
    form.appendChild(csrf);

    const cartInput = document.createElement('input');
    cartInput.type = 'hidden';
    cartInput.name = 'cart';
    cartInput.value = JSON.stringify(cartData);
    form.appendChild(cartInput);

    document.body.appendChild(form);
    form.submit();
  });
}

function toggleCartMobile() {
  const sidebar = document.querySelector('.cart-sidebar');
  if (sidebar) {
    sidebar.style.display = sidebar.style.display === 'block' ? 'none' : 'block';
    sidebar.style.position = 'fixed';
    sidebar.style.bottom = '80px';
    sidebar.style.left = '1rem';
    sidebar.style.right = '1rem';
    sidebar.style.zIndex = '1000';
    sidebar.style.maxHeight = '80vh';
    sidebar.style.overflow = 'auto';
  }
}

function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== '') {
    document.cookie.split(';').forEach(cookie => {
      if (cookie.trim().startsWith(name + '=')) {
        cookieValue = decodeURIComponent(cookie.trim().slice(name.length + 1));
      }
    });
  }
  return cookieValue;
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', initCart);
