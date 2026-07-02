export default async function handler(req, res) {
  const { matchId } = req.query;
  if (!matchId) {
    return res.status(400).json({ error: "Missing matchId" });
  }

  try {
    const fotmobRes = await fetch(`https://www.fotmob.com/api/data/matchDetails?matchId=${matchId}`, {
      headers: {
        "accept": "*/*",
        "accept-language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36",
      }
    });

    if (!fotmobRes.ok) {
      return res.status(fotmobRes.status).json({ error: "Fotmob API Error" });
    }

    const data = await fotmobRes.json();
    
    // Extract only the needed fields for tooltip
    const filtered_data = {
      header: {
        status: {
          reason: data?.header?.status?.reason || null,
          whoLostOnPenalties: data?.header?.status?.whoLostOnPenalties || null
        }
      },
      general: {
        homeTeam: { name: data?.general?.homeTeam?.name || null },
        awayTeam: { name: data?.general?.awayTeam?.name || null }
      },
      content: {
        matchFacts: {
          infoBox: {
            Stadium: data?.content?.matchFacts?.infoBox?.Stadium || null
          }
        }
      }
    };
    res.setHeader("Cache-Control", "no-cache, no-store, must-revalidate");
    res.status(200).json(filtered_data);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
}
