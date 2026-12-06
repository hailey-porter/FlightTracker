// Flight tracking dashboard JavaScript

document.addEventListener('DOMContentLoaded', () => {
    // Auto-focus search input
    const searchInput = document.getElementById('tailnum-search');
    if (searchInput) {
        searchInput.focus();
    }
});

// Search function (placeholder - connects to API)
async function searchFlight() {
    const tailnum = document.getElementById('tailnum-search').value.trim().toUpperCase();
    
    if (!tailnum) {
        alert('Please enter a tail number');
        return;
    }
    
    try {
        // TODO: Connect to actual flight data API
        const flightsGrid = document.getElementById('flights-grid');
        
        // Example response structure
        const flightData = {
            tailnum: tailnum,
            callsign: `UAL${Math.floor(Math.random() * 9000) + 1000}`,
            status: 'en-route',
            position: {
                lat: 40.7128,
                lon: -74.0060,
                alt: 35000
            }
        };
        
        // Create flight card
        const card = document.createElement('div');
        card.className = 'flight-card';
        card.innerHTML = `
            <h2>${flightData.tailnum} (${flightData.callsign})</h2>
            <p><strong>Position:</strong> ${flightData.position.lat}, ${flightData.position.lon}</p>
            <p><strong>Altitude:</strong> ${flightData.position.alt} ft</p>
            <span class="status-indicator" style="background: ${getStatusColor(flightData.status)}">${flightData.status}</span>
        `;
        
        flightsGrid.appendChild(card);
    } catch (error) {
        console.error('Search failed:', error);
    }
}

function getStatusColor(status) {
    const colors = {
        'en-route': '#28a745',
        'climbing': '#007bff',
        'descending': '#ffc107',
        'approaching': '#fd7e14',
        'at-airport': '#28a745',
        'landed': '#28a745',
        'undetectable': '#dc3545'
    };
    return colors[status] || '#6c757d';
}
