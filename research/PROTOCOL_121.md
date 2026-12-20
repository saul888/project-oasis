# OASIS 121 · Exploratory panel replication

**Research author · Denzel Mboya**

This follow-up was designed after seeing the ideal 119 outcome. It uses 128 new scenes (81500 through 81627). Development uses 60500 through 60507. Keep all five policies, paired actuation, two opposed recovery conditions, scoring, all contrasts and diagnostics as in the [first protocol](PROTOCOL_119_120.md).

For each scene, sample an equally likely initial sign and independently retain it with probability 0.70. Unlike 119 and 120, sign proportions are not fixed. Initial absolute gain ranges from 0.65 to 1.15. Task gain magnitude multiplies it by 0.8 to 1.2. Return fraction ranges from 0.85 to 1.0, horizontal offset from −10 to 10 mm and noise standard deviation is 2 mm. Use both cylinders and cubes. The auxiliary camera has a random y offset within ±150 mm and aims at the center of the scene. An opaque, collision-free visual panel at height 0.50 m obscures one side with the edge shifted by up to 9 mm from center. Render the full RGB-D image through this geometry instead of removing image columns. Remove the panel before the second attempt. Exact half-image coverage only applies to 119–120.

Check the two signed effects and interaction with the same block bootstrap on consecutive sets of eight independent scenes. Do not discard blocks with unexpected polarity proportions or failures. No tuning on the new scenes. This experiment changes several variables together and cannot isolate their respective effects. In the common runner only the defaulted scene factory argument was added for this replication.
