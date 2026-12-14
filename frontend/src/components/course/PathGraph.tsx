/* ── PathGraph ───────────────────────────────────────────────────────────────
   Renders a sinusoidal SVG "winding road" with VideoNode items alternating
   left and right.  Phase-group dividers (section badges) float between nodes
   wherever the lesson phase label changes. Friend / current-user avatars are
   pinned above whichever node they are currently at. */

import type { Lesson } from "../../types";
import VideoNode from "./VideoNode";
import type { FriendProgress } from "../../pages/CoursePage";

/* ── Prop types ─────────────────────────────────────────────────────────────*/
interface Props {
  lessons: Lesson[];
  courseId: number;
  completedLessons: Record<number, boolean>;
  friends?: FriendProgress[];
  currentUser?: {
    user_id: number;
    name: string;
    avatar_url: string | null;
    active_index: number; // index of the lesson the user is currently on
  };
}

/**
 * PathGraph renders a sinusoidal SVG path with VideoNode items
 * alternating left and right along the path — like a winding road.
 */
export default function PathGraph({
  lessons,
  courseId,
  completedLessons,
  friends = [],
  currentUser,
}: Props) {
  /* ── Layout constants ────────────────────────────────────────────────────
     NODE_HEIGHT  → base vertical spacing between consecutive node centres
     SECTION_GAP  → extra vertical space inserted between phase groups
     SVG_WIDTH    → fixed canvas width; nodes are centred within it
     amp          → how far left/right nodes swing from the centre line     */
  const activeIndex = lessons.findIndex((l) => !completedLessons[l.id]);
  const NODE_HEIGHT = 240;
  const SECTION_GAP = 180;
  const SVG_WIDTH = 600;
  const cx = SVG_WIDTH / 2;
  const amp = 90; // horizontal amplitude

  /* ── Phase tracking ──────────────────────────────────────────────────────
     Walk lessons in order to detect phase-group boundaries.
     currentSectionIndex increments each time the phase label changes,
     which pushes subsequent nodes further down via SECTION_GAP. */
  let currentSectionIndex = 0;
  let currentPhase = "Phase 1";

  if (lessons.length > 0) {
    const firstValid = lessons.find((l) => l.phase && l.phase.trim() !== "");
    if (firstValid) {
      currentPhase = firstValid.phase!.trim();
    }
  }

  /* ── Build node coordinate list (pts) ───────────────────────────────────
     Each entry stores the x/y pixel position for that lesson's node,
     along with its section index and phase name for divider placement. */
  const pts = lessons.map((lesson, i) => {
    const rawPhase = lesson.phase?.trim();
    const phaseName = rawPhase && rawPhase !== "" ? rawPhase : currentPhase;

    // If phase changes, we increment section index
    if (i > 0 && phaseName !== currentPhase) {
      currentSectionIndex++;
      currentPhase = phaseName;
    }

    return {
      x: i % 2 === 0 ? cx - amp : cx + amp, // alternate left / right
      y: 100 + i * NODE_HEIGHT + currentSectionIndex * SECTION_GAP,
      sectionIndex: currentSectionIndex,
      phaseName: currentPhase,
    };
  });

  // Total SVG canvas height needed to contain all nodes plus bottom padding
  const totalHeight = pts.length > 0 ? pts[pts.length - 1].y + 100 : 0;

  /* ── Build section dividers ─────────────────────────────────────────────
     A divider (phase badge) is placed at y=0 for the first phase, then
     halfway between the last node of the old phase and the first node of
     the new phase whenever the section index increments. */
  const dividers = [];
  if (pts.length > 0) {
    // First divider is always at the top
    dividers.push({ id: 0, y: 0, label: pts[0].phaseName });

    // Find where section index changes
    let lastSection = 0;
    for (let i = 1; i < pts.length; i++) {
      if (pts[i].sectionIndex > lastSection) {
        // Place divider halfway between previous node and current node
        const yPos = (pts[i - 1].y + pts[i].y) / 2;
        dividers.push({ id: pts[i].sectionIndex, y: yPos, label: pts[i].phaseName });
        lastSection = pts[i].sectionIndex;
      }
    }
  }

  /* ── SVG path builder ───────────────────────────────────────────────────
     Generates an SVG cubic-Bézier "d" string through the supplied points.
     The path always starts at the top-centre (cx, 0) so there is a lead-in
     segment before the first node. */
  const buildPath = (pointsToDraw: typeof pts) => {
    if (pointsToDraw.length === 0) return "";
    let d = `M ${cx} 0`;
    pointsToDraw.forEach((pt, i) => {
      const prevY = i === 0 ? 0 : pointsToDraw[i - 1].y;
      const cp1y = prevY + (pt.y - prevY) * 0.4;
      const cp2y = pt.y - (pt.y - prevY) * 0.4;
      const prevX = i === 0 ? cx : pointsToDraw[i - 1].x;
      d += ` C ${prevX} ${cp1y}, ${pt.x} ${cp2y}, ${pt.x} ${pt.y}`;
    });
    return d;
  };

  /* ── Active (completed) path slice ─────────────────────────────────────
     activePoints covers all nodes up to (but not including) the first
     incomplete lesson, so the blue overlay only covers completed segments. */
  const activePoints = activeIndex === -1 ? pts : pts.slice(0, activeIndex);

  // Aggregate all users (current + friends) to place on the graph
  const allUsers = [...friends];
  if (currentUser) allUsers.push(currentUser);

  /* ── Render ─────────────────────────────────────────────────────────────*/
  return (
    <div className="path-graph-container" style={{ position: "relative", minHeight: totalHeight }}>
      {/* ── SVG layer: draws the dashed background path and the solid
           blue completed-progress overlay on top of it ── */}
      <svg
        className="path-svg"
        width={SVG_WIDTH}
        height={totalHeight}
        viewBox={`0 0 ${SVG_WIDTH} ${totalHeight}`}
        preserveAspectRatio="xMidYMin meet"
      >
        {/* Base dark dashed path — represents the full course route */}
        <path
          d={buildPath(pts)}
          stroke="var(--color-path)"
          strokeWidth="4"
          fill="none"
          strokeDasharray="12 12"
          strokeLinecap="round"
        />
        {/* Solid blue overlay — covers only the completed portion of the path */}
        {activePoints.length > 0 && (
          <path
            d={buildPath(activePoints)}
            stroke="var(--accent)"
            strokeWidth="6"
            fill="none"
            strokeLinecap="round"
          />
        )}
      </svg>

      {/* ── HTML node layer: absolutely positioned over the SVG ──
           Phase-badge dividers come first so nodes render on top of them. */}
      <div
        className="path-nodes"
        style={{
          position: "absolute",
          top: 0,
          left: "50%",
          transform: "translateX(-50%)",
          width: SVG_WIDTH,
          height: totalHeight,
        }}
      >
        {/* Phase / section labels floating at each phase boundary */}
        {dividers.map((div) => (
          <div
            key={`div-${div.id}`}
            className="section-badge"
            style={{
              position: "absolute",
              left: cx,
              top: div.y,
              transform: "translate(-50%, -50%)",
              zIndex: 5,
            }}
          >
            {div.label}
          </div>
        ))}

        {/* Individual lesson nodes — each also shows avatars of any users
             (current user or friends) who are currently at that lesson. */}
        {lessons.map((lesson, i) => {
          // Users who are at this exact lesson index
          const activeUsersAtNode = allUsers.filter((u) => u.active_index === i);

          return (
            <div
              key={lesson.id}
              style={{
                position: "absolute",
                left: pts[i].x,
                top: pts[i].y,
                transform: "translate(-50%, -50%)",
                zIndex: 10,
              }}
            >
              <VideoNode
                lesson={lesson}
                courseId={courseId}
                completed={!!completedLessons[lesson.id]}
                isActive={i === activeIndex}
                side={i % 2 === 0 ? "left" : "right"}
              />

              {/* Render avatars of users who are at this node */}
              {activeUsersAtNode.length > 0 && (
                <div
                  style={{
                    position: "absolute",
                    top: "-32px",
                    left: "50%",
                    transform: "translateX(-50%)",
                    display: "flex",
                    gap: "4px",
                    alignItems: "center",
                    background: "var(--bg-elevated)",
                    padding: "4px 6px",
                    borderRadius: "16px",
                    border: "1px solid var(--color-border)",
                    boxShadow: "var(--shadow-sm)",
                    pointerEvents: "none",
                  }}
                >
                  {activeUsersAtNode.map((u) => (
                    <div
                      key={u.user_id}
                      title={u.name}
                      style={{
                        width: "24px",
                        height: "24px",
                        borderRadius: "50%",
                        background: "var(--accent)",
                        color: "#fff",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        fontSize: "12px",
                        fontWeight: "bold",
                      }}
                    >
                      {u.avatar_url ? (
                        <img
                          src={u.avatar_url}
                          alt={u.name}
                          style={{ width: "100%", height: "100%", borderRadius: "50%" }}
                        />
                      ) : (
                        u.name.charAt(0).toUpperCase()
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
