import React from 'react';
import {
  ComponentPricing,
  formatPurchaseDate,
  formatUsd,
  formatVnd,
  getDiscountPercent,
} from '../data/buildData';

interface ComponentPriceProps {
  pricing: ComponentPricing;
  variant?: 'card' | 'showcase';
}

export const ComponentPrice: React.FC<ComponentPriceProps> = ({
  pricing,
  variant = 'card',
}) => {
  const discountPct = getDiscountPercent(pricing.priceVnd, pricing.originalPriceVnd);
  const dateLabel = formatPurchaseDate(pricing.purchaseDate);

  if (pricing.includedWith) {
    return (
      <div className={`price-strip price-strip--${variant}`}>
        <div className="price-main-row">
          <span className="price-vnd">Included</span>
          <span className="price-usd">0₫ / $0.00</span>
        </div>
        <div className="price-meta-row">
          <span>Pre-installed with {pricing.includedWith}</span>
        </div>
      </div>
    );
  }

  return (
    <div className={`price-strip price-strip--${variant}`}>
      <div className="price-main-row">
        <span className="price-vnd">{formatVnd(pricing.priceVnd)}</span>
        <span className="price-usd">{formatUsd(pricing.priceVnd)} USD</span>
        {discountPct !== null && (
          <span className="price-pill price-pill--discount">-{discountPct}%</span>
        )}
        {pricing.estimated && (
          <span className="price-pill price-pill--estimated">Estimated</span>
        )}
      </div>

      <div className="price-meta-row">
        {pricing.originalPriceVnd && pricing.originalPriceVnd > pricing.priceVnd && (
          <span className="price-original">
            Was {formatVnd(pricing.originalPriceVnd)} ({formatUsd(pricing.originalPriceVnd)})
          </span>
        )}
        {dateLabel && <span className="price-date">Purchased {dateLabel}</span>}
        {pricing.estimated && !dateLabel && (
          <span className="price-date">Placeholder estimate — editable in specs.json</span>
        )}
      </div>
    </div>
  );
};
