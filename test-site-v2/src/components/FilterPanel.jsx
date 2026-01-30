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
    <div className="sidebar-filters">
      <details className="filter-accordion" open>
        <summary className="filter-heading">Product Categories</summary>
        <div className="category-list">
          {categories.map(category => (
            <div key={category} className="category-item">
              <label className="category-label">
                <input
                  type="checkbox"
                  className="category-filter-option"
                  checked={selectedCategories.includes(category)}
                  onChange={() => handleCheckboxChange(category)}
                />
                <span className="category-name">{category}</span>
              </label>
            </div>
          ))}
        </div>
      </details>
    </div>
  );
}

export default FilterPanel;
