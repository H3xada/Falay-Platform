// Plain-language copy: lead with a status anyone understands, numbers second.
export const workloadCopy = {
  en: {
    title: "Workload", mine: "My workload", description: "Who has too much work this week, and who has room.",
    week: "Week of", team: "Team", all: "All teams", refresh: "Refresh", loading: "Loading workload…",
    error: "Could not load workload. Check your connection and try again.", retry: "Try again",
    denied: "This workspace or filter is no longer available. Choose another workspace or clear the filter.",
    invalid: "Choose a valid date between 1900 and 9998.", clear: "Clear filters",
    empty: "No active people in this team.", unknown: "Not known", person: "Team member",
    planned: "Planned", available: "Available", hours: "h", percent: "of available time",
    overload: "hours above available time", details: "Show numbers",
    unallocated: "Estimated hours not yet given a week", tasks: "Open tasks", missing: "Tasks without an estimate",
    basis: "Based on the hours planned in tasks and each person's weekly schedule, minus approved leave and holidays. It is a plan, not tracked time. AI analysis is not available yet.",
    scope: "Each person's card counts all their work, in every team.",
    unassigned: "Work without an assignee", unassignedNote: "Not yet given to anyone, so not counted in the cards above.",
    open: "Open tasks", noWork: "No tasks planned for this week.",
    help: "How to read this", helpBody: "Each card answers one question: does this person have the right amount of work this week? Red means too much, green means there is room, and grey means Falay needs more information first (for example a weekly schedule or a task estimate).",
    summary: (over: number, info: number) =>
      over + info === 0 ? "Everyone's plan fits their available time this week."
        : [over ? `${over} ${over === 1 ? "person has" : "people have"} too much work` : "",
           info ? `${info} ${info === 1 ? "person needs" : "people need"} more information` : ""].filter(Boolean).join(" · ") + ".",
    status: {
      over: "Too much work", room: "Has room", full: "Fully booked", none: "No time this week", info: "Needs information",
    },
    sentence: {
      over: (p: string, a: string, x: string) => `${p} h planned but only ${a} h available — ${x} h too many.`,
      room: (p: string, a: string, x: string) => `${p} h planned of ${a} h available — ${x} h free.`,
      full: (p: string, a: string) => `${p} h planned of ${a} h available.`,
      none: (p: string) => `No available hours this week${p !== "0" ? `, but ${p} h are planned` : ""}.`,
      info: (p: string) => `${p} h planned. Fix the items below to see if this person has room.`,
    },
    capacity_unknown: "Add this person's weekly schedule (Team page).",
    inputs_incomplete: "Some workload information is missing.",
    estimate_needed: "Some tasks need an hours estimate (Tasks page).",
    unallocated_effort: "Some estimated hours are not planned into a week yet (Tasks page).",
    no_available_capacity: "No available task hours in this week.",
    recorded_overload: "Planned work is more than the available time.",
    incomplete: "The plan is incomplete. Spare time cannot be confirmed.",
  },
  ar: {
    title: "عبء العمل", mine: "عبء عملي", description: "من لديه عمل أكثر من اللازم هذا الأسبوع، ومن لديه وقت متاح.",
    week: "أسبوع يبدأ في", team: "الفريق", all: "كل الفرق", refresh: "تحديث", loading: "جارٍ تحميل عبء العمل…",
    error: "تعذّر تحميل عبء العمل. تحقق من الاتصال وحاول مرة أخرى.", retry: "حاول مرة أخرى",
    denied: "مساحة العمل أو عامل التصفية لم يعد متاحاً. اختر مساحة أخرى أو امسح التصفية.",
    invalid: "اختر تاريخاً صالحاً بين عامي 1900 و9998.", clear: "مسح التصفية",
    empty: "لا يوجد أعضاء نشطون في هذا الفريق.", unknown: "غير معروف", person: "عضو الفريق",
    planned: "المخطط", available: "المتاح", hours: "س", percent: "من الوقت المتاح",
    overload: "ساعات تتجاوز الوقت المتاح", details: "عرض الأرقام",
    unallocated: "ساعات مقدّرة لم يُحدَّد لها أسبوع", tasks: "المهام المفتوحة", missing: "مهام بلا تقدير",
    basis: "يعتمد العرض على الساعات المخططة في المهام والجدول الأسبوعي لكل شخص، بعد خصم الإجازات والعطلات المعتمدة. هذه خطة وليست وقتاً مسجلاً. تحليل الذكاء الاصطناعي غير متاح بعد.",
    scope: "تحتسب بطاقة كل شخص كل عمله في جميع الفرق.",
    unassigned: "عمل لم يُسند بعد", unassignedNote: "لم يُسند لأحد بعد، لذلك لا يُحتسب في البطاقات أعلاه.",
    open: "المهام المفتوحة", noWork: "لا توجد مهام مخططة لهذا الأسبوع.",
    help: "كيف تقرأ هذه الصفحة", helpBody: "كل بطاقة تجيب عن سؤال واحد: هل لدى هذا الشخص القدر المناسب من العمل هذا الأسبوع؟ الأحمر يعني عملاً أكثر من اللازم، والأخضر يعني وجود وقت متاح، والرمادي يعني أن فلي يحتاج معلومات إضافية أولاً (مثل الجدول الأسبوعي أو تقدير المهمة).",
    summary: (over: number, info: number) =>
      over + info === 0 ? "خطة الجميع تتناسب مع وقتهم المتاح هذا الأسبوع."
        : [over ? (over === 1 ? "شخص واحد لديه عمل أكثر من اللازم" : `${over} أشخاص لديهم عمل أكثر من اللازم`) : "", info ? (info === 1 ? "شخص واحد يحتاج معلومات إضافية" : `${info} أشخاص يحتاجون معلومات إضافية`) : ""].filter(Boolean).join(" · ") + ".",
    status: {
      over: "عمل أكثر من اللازم", room: "لديه وقت متاح", full: "مشغول بالكامل", none: "لا وقت هذا الأسبوع", info: "يحتاج معلومات",
    },
    sentence: {
      over: (p: string, a: string, x: string) => `${p} س مخططة والمتاح ${a} س فقط — بزيادة ${x} س.`,
      room: (p: string, a: string, x: string) => `${p} س مخططة من ${a} س متاحة — ${x} س متبقية.`,
      full: (p: string, a: string) => `${p} س مخططة من ${a} س متاحة.`,
      none: (p: string) => `لا توجد ساعات متاحة هذا الأسبوع${p !== "0" ? `، لكن ${p} س مخططة` : ""}.`,
      info: (p: string) => `${p} س مخططة. أكمل العناصر أدناه لمعرفة إن كان لديه وقت متاح.`,
    },
    capacity_unknown: "أضف الجدول الأسبوعي لهذا الشخص (صفحة الفريق).",
    inputs_incomplete: "بعض معلومات عبء العمل غير متوفرة.",
    estimate_needed: "بعض المهام تحتاج إلى تقدير الساعات (صفحة المهام).",
    unallocated_effort: "بعض الساعات المقدّرة لم تُخطط في أسبوع بعد (صفحة المهام).",
    no_available_capacity: "لا توجد ساعات متاحة للمهام هذا الأسبوع.",
    recorded_overload: "العمل المخطط أكثر من الوقت المتاح.",
    incomplete: "الخطة غير مكتملة. لا يمكن تأكيد وجود وقت إضافي متاح.",
  },
} as const;

export type WorkloadStatus = "over" | "room" | "full" | "none" | "info";
