import React, { useState, useMemo } from 'react';
import SearchBar from './components/SearchBar';
import FilterPanel from './components/FilterPanel';
import ProductList from './components/ProductList';
import { products } from './data/products';

function App() {
  const [searchTerm, setSearchTerm] = useState('');
  const [appliedSearch, setAppliedSearch] = useState('');
  const [selectedCategories, setSelectedCategories] = useState([]);
  const [cartCount, setCartCount] = useState(0);
  const [notification, setNotification] = useState('');

  const filteredProducts = useMemo(() => {
    return products.filter(product => {
      // Filter by search term
      const matchesSearch = appliedSearch === '' || 
        product.name.toLowerCase().includes(appliedSearch.toLowerCase()) ||
        product.description.toLowerCase().includes(appliedSearch.toLowerCase());
      
      // Filter by category
      const matchesCategory = selectedCategories.length === 0 || 
        selectedCategories.includes(product.category);
      
      return matchesSearch && matchesCategory;
    });
  }, [appliedSearch, selectedCategories]);

  const handleSearchClick = () => {
    setAppliedSearch(searchTerm);
  };

  const handleAddToCart = (product) => {
    setCartCount(prev => prev + 1);
    setNotification(`Added "${product.name}" to basket!`);
    setTimeout(() => setNotification(''), 3000);
  };

  return (
    <div className="app">
      <header className="header">
        <h1>Product Search</h1>
        <div className="cart-info">
          <span className="cart-icon">🛒</span>
          <span className="cart-count">{cartCount}</span>
        </div>
      </header>

      {notification && (
        <div className="notification">
          {notification}
        </div>
      )}

      <main className="main-content">
        <aside className="sidebar">
          <FilterPanel 
            selectedCategories={selectedCategories}
            onCategoryChange={setSelectedCategories}
          />
        </aside>

        <section className="content">
          <SearchBar 
            searchTerm={searchTerm}
            onSearchChange={setSearchTerm}
            onSearchClick={handleSearchClick}
          />
          <ProductList 
            products={filteredProducts}
            onAddToCart={handleAddToCart}
          />
        </section>
      </main>

      <footer className="footer">
        <p>Test Site V2 - Structural Changes Applied</p>
      </footer>
    </div>
  );
}

export default App;
