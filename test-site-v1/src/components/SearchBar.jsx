import React from 'react';

function SearchBar({ searchTerm, onSearchChange, onSearchClick }) {
  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      onSearchClick();
    }
  };

  return (
    <div className="search-bar">
      <input
        id="search-input"
        type="text"
        placeholder="Search..."
        aria-label="Search products"
        value={searchTerm}
        onChange={(e) => onSearchChange(e.target.value)}
        onKeyPress={handleKeyPress}
      />
      <button 
        className="search-btn"
        onClick={onSearchClick}
      >
        Search
      </button>
    </div>
  );
}

export default SearchBar;
