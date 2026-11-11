/**
 * Green Deployment & Regulatory Compliance Matchmaker
 * Framework: Express.js (Node.js)
 */
const express = require('express');
const app = express();
const PORT = process.env.PORT || 3002;

app.use(express.json());

app.post('/api/v1/green/evaluate-region', (req, res) => {
    const { cloudProvider, targetRegion, workloadComputeHours } = req.body;
    
    if (!cloudProvider || !targetRegion) {
        return res.status(400).json({ error: "Cloud provider and target region are required." });
    }

    // Heuristic carbon intensity simulation (gCO2eq/kWh)
    const carbonIntensityMap = {
        'us-east-1': 380,
        'ca-central-1': 30,
        'eu-west-1': 110,
        'us-west-2': 180
    };

    const intensity = carbonIntensityMap[targetRegion] || 250;
    const estimatedEmissionsKg = (workloadComputeHours || 100) * 0.25 * (intensity / 1000);

    console.log(`[Green-Hub] Evaluated carbon footprint for ${targetRegion}`);

    res.status(200).json({
        cloudProvider,
        targetRegion,
        carbonIntensityGco2PerKwh: intensity,
        estimatedCarbonEmissionsKg: parseFloat(estimatedEmissionsKg.toFixed(2)),
        complianceRating: intensity < 150 ? "Tier-1 Green Certified" : "Standard Offset Required"
    });
});

app.listen(PORT, () => {
    console.log(`Green Deployment Hub microservice running on port ${PORT}`);
});