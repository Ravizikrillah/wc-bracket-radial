export default async function handler(req, res) {
  try {
    const fotmobRes = await fetch("https://www.fotmob.com/api/data/leagues?id=77&ccode3=IDN", {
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
    
    // Deep filter playoff data to ONLY include exactly what the frontend needs
    if (data.playoff && data.playoff.rounds) {
      const filteredRounds = data.playoff.rounds.map(round => {
        return {
          roundName: round.roundName,
          matchups: round.matchups.map(matchup => {
            return {
              matchId: matchup.matchId,
              winner: matchup.winner,
              homeTeam: typeof matchup.homeTeam === 'string' ? { name: matchup.homeTeam, shortName: matchup.homeTeam } : (matchup.homeTeam ? {
                name: matchup.homeTeam.name,
                shortName: matchup.homeTeam.shortName,
                score: matchup.homeTeam.score
              } : null),
              awayTeam: typeof matchup.awayTeam === 'string' ? { name: matchup.awayTeam, shortName: matchup.awayTeam } : (matchup.awayTeam ? {
                name: matchup.awayTeam.name,
                shortName: matchup.awayTeam.shortName,
                score: matchup.awayTeam.score
              } : null),
              matches: (matchup.matches || []).map(m => {
                return {
                  matchId: m.matchId,
                  status: m.status ? {
                    utcTime: m.status.utcTime,
                    finished: m.status.finished,
                    started: m.status.started,
                    reason: m.status.reason
                  } : null
                };
              })
            };
          })
        };
      });
      res.setHeader("Cache-Control", "no-cache, no-store, must-revalidate");
      return res.status(200).json({ playoff: { rounds: filteredRounds } });
    }

    res.setHeader("Cache-Control", "no-cache, no-store, must-revalidate");
    res.status(200).json(data);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
}
