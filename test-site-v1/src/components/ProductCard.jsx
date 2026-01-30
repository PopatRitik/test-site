import React from 'react';

function ProductCard({ product, onAddToCart }) {
  return (
    <div className="product-card" data-product-id={product.id}>
      <div className="product-image">
        <span className="product-emoji">
          {product.category === 'Electronics' ? '💻' : 
           product.category === 'Clothing' ? '👕' : '📚'}
        </span>
      </div>
      <div className="product-info">
        <h4 className="product-title">{product.name}</h4>
        <p className="product-description">{product.description}</p>
        <p className="product-category">{product.category}</p>
        <p className="product-price">${product.price.toFixed(2)}</p>
      </div>
      <button 
        className="add-to-cart-btn"
        onClick={() => onAddToCart(product)}
      >
        Add to Cart
      </button>
    </div>
  );
}

export default ProductCard;
