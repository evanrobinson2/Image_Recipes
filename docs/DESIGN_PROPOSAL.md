# Style Kitchen - iPad Design Proposal

## Design Philosophy
**Picture-First, Touch-Optimized, Minimal Text**

## Layout Structure

### 1. Header Bar (Top)
- **Left**: App logo/icon (pony emoji)
- **Center**: "Style Kitchen" title (minimal text)
- **Right**: Menu icon (☰) for settings/help

### 2. Main Content Area (Split View)
- **Left Panel (40%)**: Ingredient Tray
  - Scrollable grid of large ingredient cards
  - Each card: Large icon (60px+) on top, name below
  - Color-coded borders by category
  - Smooth scrolling with visual feedback
  
- **Right Panel (60%)**: Recipe Workspace
  - Large 3x3 grid (120px+ per slot)
  - Visual drop zones with clear feedback
  - Filled slots show icon + name

### 3. Bottom Action Bar (Fixed)
- Large "Create Picture" button (full width, 80px+ height)
- Always visible, sticky footer

### 4. Pop-Outs & Modals

#### Menu Tray (Slide from right)
- Settings
- Help/Instructions
- About

#### Text Input Modal (Center overlay)
- Large text area
- Voice input option (microphone icon)
- Close button

#### Photo Upload Modal (Center overlay)
- Camera button
- Photo library button
- Preview area
- Close button

## Visual Design Elements

### Touch Targets
- Minimum 44x44px (Apple HIG)
- Preferred: 60-80px for primary actions
- Large buttons: 80-100px height

### Color System
- Category colors for visual organization
- High contrast for accessibility
- Soft pastels for kid-friendly feel

### Typography
- Large, readable fonts (minimum 16px)
- Emoji/icons as primary communication
- Text as secondary support

### Animations
- Smooth transitions (0.3s)
- Bounce feedback on interactions
- Visual drag feedback

## Interaction Patterns

1. **Drag & Drop**: Visual feedback during drag
2. **Tap to Remove**: Large X button on filled slots
3. **Long Press**: Context menu (future)
4. **Swipe**: Dismiss modals

## Responsive Breakpoints
- iPad Portrait: 768px - 1024px
- iPad Landscape: 1024px - 1366px
- Optimize for both orientations

