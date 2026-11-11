/**
 * Food Rescue US & Community Aid Matching Server
 * Framework: Express.js (Node.js)
 */
const express = require('express');
const app = express();
const PORT = process.env.PORT || 3001;

app.use(express.json());

app.post('/api/v1/aid/match-route', (req, res) => {
    const { donorId, surplusWeightKg, foodCategory, zipCode } = req.body;
    
    if (!donorId || !surplusWeightKg) {
        return res.status(400).json({ error: "Missing required donor telemetry parameters." });
    }

    console.log(`[Aid-Matching] Processing surplus rescue route for donor ${donorId}`);
    
    res.status(200).json({
        donorId,
        surplusWeightKg,
        foodCategory: foodCategory || "Perishable Goods",
        assignedShelterDepot: `Depot-Hub-${zipCode || "11412"}`,
        dispatchStatus: "Optimized for immediate refrigerated pickup"
    });
});

app.listen(PORT, () => {
    console.log(`Aid Matching microservice running on port ${PORT}`);
});