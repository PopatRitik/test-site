import React from 'react';
import ProductCard from './ProductCard';

function ProductList({ products, onAddToCart }) {
  if (products.length === 0) {
    return (
      <div className="product-list">
        <p className="no-results">No products found matching your criteria.</p>
      </div>
    );
  }

  return (
    <div className="product-list">
      <p className="results-count">{products.length} products found</p>
      <div className="product-grid">
        {products.map(product => (
          <ProductCard 
            key={product.id} 
            product={product} 
            onAddToCart={onAddToCart}
          />
        ))}
      </div>
    </div>
  );
}

export default ProductList;
