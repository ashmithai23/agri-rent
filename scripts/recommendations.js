async function fetchRecommendations(payload) {
  try {
    const resp = await fetch('/api/recommend-machines', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    return await resp.json();
  } catch (err) {
    return { errors: { code: 'NETWORK', message: String(err) }, recommendations: [] };
  }
}

function renderRecommendations(data) {
  const el = document.getElementById('recommendations');
  if (!el) return;
  el.innerHTML = '';
  if (data.errors) {
    el.innerText = data.errors.message || 'No recommendations available.';
    return;
  }
  const recs = data.recommendations || [];
  if (recs.length === 0) {
    el.innerText = 'No machines matched your request.';
    return;
  }
  const list = document.createElement('div');
  recs.slice(0,3).forEach(r => {
    const card = document.createElement('div');
    card.className = 'rec-card';
    card.style.border = '1px solid #ddd';
    card.style.padding = '8px';
    card.style.marginBottom = '8px';
    card.innerHTML = `<strong>${r.make} ${r.model}</strong> (${r.type}) - Score: ${r.score}<br/>Cost/day: ${r.estimated_daily_cost}<br/>Reasons: ${r.fit_reasons.join(', ')}`;
    list.appendChild(card);
  });
  el.appendChild(list);
}

// Example: read a JSON blob from a page variable or build from form
async function runRecommendationsExample() {
  // try to find payload on the page (page should provide `recommendationPayload` if available)
    const payload = window.recommendationPayload || null;
    if (!payload) {
        const el = document.getElementById('recommendations');
        if (el) el.innerText = 'Recommendation payload not provided on this page.';
        return;
    }
    // Helpful guidance when inventory is empty
    if (!Array.isArray(payload.inventory) || payload.inventory.length === 0) {
        const el = document.getElementById('recommendations');
        if (el) el.innerText = 'No inventory found on this page. Add available machines to the payload to receive recommendations.';
        return;
    }
  const data = await fetchRecommendations(payload);
  renderRecommendations(data);
}

document.addEventListener('DOMContentLoaded', () => {
  // Auto-run if payload exists
  if (window.recommendationPayload) runRecommendationsExample();
});
class RecommendationEngine {
    constructor() {
        this.userPreferences = JSON.parse(localStorage.getItem('userPreferences')) || {};
        this.userHistory = JSON.parse(localStorage.getItem('userRentalHistory')) || [];
    }

    // Content-based filtering based on machinery attributes
    getSimilarMachinery(machineId, limit = 4) {
        const targetMachine = machinery.machinery.find(m => m.id === machineId);
        if (!targetMachine) return [];

        const similarities = machinery.machinery
            .filter(m => m.id !== machineId && m.availability)
            .map(machine => ({
                machine,
                similarity: this.calculateSimilarity(targetMachine, machine)
            }))
            .sort((a, b) => b.similarity - a.similarity)
            .slice(0, limit);

        return similarities.map(item => item.machine);
    }

    calculateSimilarity(machineA, machineB) {
        let score = 0;
        
        // Category similarity (40% weight)
        if (machineA.category === machineB.category) score += 0.4;
        
        // Price range similarity (25% weight)
        const priceDiff = Math.abs(machineA.price - machineB.price);
        const maxPrice = Math.max(...machinery.machinery.map(m => m.price));
        score += 0.25 * (1 - priceDiff / maxPrice);
        
        // Rating similarity (15% weight)
        const ratingDiff = Math.abs(machineA.rating - machineB.rating);
        score += 0.15 * (1 - ratingDiff / 5);

        return score;
    }

    // Get popular machinery based on rental history and ratings
    getPopularMachinery(limit = 4) {
        const machineRentalCount = {};
        
        this.userHistory.forEach(history => {
            machineRentalCount[history.machineId] = (machineRentalCount[history.machineId] || 0) + 1;
        });

        return machinery.machinery
            .filter(machine => machine.availability)
            .map(machine => ({
                machine,
                popularity: (machineRentalCount[machine.id] || 0) + machine.rating
            }))
            .sort((a, b) => b.popularity - a.popularity)
            .slice(0, limit)
            .map(item => item.machine);
    }

    // Personalized recommendations based on user type and history
    getPersonalizedRecommendations(userId) {
        const user = auth.currentUser;
        if (!user) return this.getPopularMachinery(4);

        let recommendations = [];

        // If user has rental history, show similar items
        const userRentals = this.userHistory.filter(h => h.userId === userId);
        if (userRentals.length > 0) {
            const lastRental = userRentals[userRentals.length - 1];
            recommendations = this.getSimilarMachinery(lastRental.machineId, 4);
        } else {
            // For new users, show popular items
            recommendations = this.getPopularMachinery(4);
        }

        return recommendations.length > 0 ? recommendations : this.getPopularMachinery(4);
    }

    // Record user interaction for ML training
    recordUserInteraction(userId, machineId, interactionType) {
        const interaction = {
            userId,
            machineId,
            interactionType, // 'view', 'rent', 'wishlist'
            timestamp: new Date().toISOString()
        };

        this.userHistory.push(interaction);
        localStorage.setItem('userRentalHistory', JSON.stringify(this.userHistory));
    }

    // Render recommendations section
    renderRecommendations() {
        const user = auth.currentUser;
        if (!user) return '';

        const personalizedRecs = this.getPersonalizedRecommendations(user.id);
        
        if (personalizedRecs.length === 0) return '';

        return `
            <div class="recommendations-section">
                <h3 class="section-title">
                    <i class="fas fa-robot"></i> Recommended For You
                </h3>
                <div class="recommendation-grid">
                    ${personalizedRecs.map(machine => `
                        <div class="machinery-card" onclick="machinery.showMachineryDetail('${machine.id}')">
                            <div class="machinery-img">
                                <i class="fas fa-tractor" style="font-size: 3rem; color: var(--text-light);"></i>
                            </div>
                            <div class="machinery-info">
                                <div class="machinery-title">${machine.name}</div>
                                <div class="machinery-price">${Utils.formatCurrency(machine.price)}/${machine.priceUnit}</div>
                                <div class="rating">
                                    ${machinery.renderStars(machine.rating)}
                                </div>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    }
}

const recommendations = new RecommendationEngine();