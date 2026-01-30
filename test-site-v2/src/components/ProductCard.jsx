import React from 'react';

function ProductCard({ product, onAddToCart }) {
  return (
    <article className="item-tile" data-item-id={product.id}>
      <figure className="item-thumbnail">
        <span className="item-icon">
          {product.category === 'Electronics' ? '💻' : 
           product.category === 'Clothing' ? '👕' : '📚'}
        </span>
      </figure>
      <div className="item-details">
        <h4 className="item-name">{product.name}</h4>
        <p className="item-summary">{product.description}</p>
        <span className="item-tag">{product.category}</span>
        <p className="item-cost">${product.price.toFixed(2)}</p>
      </div>
      <button 
        className="basket-add-button"
        onClick={() => onAddToCart(product)}
      >
        Add to Basket
      </button>
    </article>
  );
}

export default ProductCard;
