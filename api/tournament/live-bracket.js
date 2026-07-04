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
          participantCount: round.participantCount,
          stage: round.stage,
          started: round.started,
          matchups: round.matchups.map(matchup => {
            return {
              homeTeamId: matchup.homeTeamId,
              awayTeamId: matchup.awayTeamId,
              drawOrder: matchup.drawOrder,
              stage: matchup.stage,
              bestOf: matchup.bestOf,
              winner: matchup.winner,
              homeScore: matchup.homeScore,
              awayScore: matchup.awayScore,
              homeTeam: matchup.homeTeam,
              awayTeam: matchup.awayTeam,
              homeTeamShortName: matchup.homeTeamShortName,
              awayTeamShortName: matchup.awayTeamShortName,
              tbdTeam1: matchup.tbdTeam1,
              tbdTeam2: matchup.tbdTeam2,
              matches: (matchup.matches || []).map(m => {
                return {
                  matchId: m.matchId,
                  home: m.home,
                  away: m.away,
                  pageUrl: m.pageUrl,
                  status: m.status ? {
                    utcTime: m.status.utcTime,
                    finished: m.status.finished,
                    started: m.status.started,
                    cancelled: m.status.cancelled,
                    awarded: m.status.awarded,
                    scoreStr: m.status.scoreStr,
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
