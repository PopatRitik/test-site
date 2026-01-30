import React from 'react';

function SearchBar({ searchTerm, onSearchChange, onSearchClick }) {
  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      onSearchClick();
    }
  };

  return (
    <div className="search-container">
      <div className="search-input-wrapper">
        <span className="search-icon">🔍</span>
        <input
          className="product-search-field"
          type="text"
          placeholder="What are you looking for?"
          aria-label="Product finder"
          value={searchTerm}
          onChange={(e) => onSearchChange(e.target.value)}
          onKeyPress={handleKeyPress}
        />
      </div>
      <button 
        className="query-submit-button"
        onClick={onSearchClick}
      >
        Find Products
      </button>
    </div>
  );
}

export default SearchBar;
