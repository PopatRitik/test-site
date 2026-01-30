import React from 'react';
import { categories } from '../data/products';

function FilterPanel({ selectedCategories, onCategoryChange }) {
  const handleCheckboxChange = (category) => {
    if (selectedCategories.includes(category)) {
      onCategoryChange(selectedCategories.filter(c => c !== category));
    } else {
      onCategoryChange([...selectedCategories, category]);
    }
  };

  return (
    <div className="filter-panel">
      <h3>Categories</h3>
      <div className="filter-options">
        {categories.map(category => (
          <label key={category} className="filter-label">
            <input
              type="checkbox"
              className="filter-checkbox"
              checked={selectedCategories.includes(category)}
              onChange={() => handleCheckboxChange(category)}
            />
            {category}
          </label>
        ))}
      </div>
    </div>
  );
}

export default FilterPanel;
