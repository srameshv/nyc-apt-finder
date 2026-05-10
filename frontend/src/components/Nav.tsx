import Link from "next/link";

export function Nav() {
  return (
    <nav className="bg-white border-b border-gray-200 sticky top-0 z-10">
      <div className="max-w-6xl mx-auto px-4 flex items-center gap-6 h-14">
        <Link href="/" className="font-semibold text-brand-600 text-sm">
          NYC Apartments
        </Link>
        <Link href="/" className="text-sm text-gray-600 hover:text-gray-900">
          Listings
        </Link>
        <Link href="/pipeline" className="text-sm text-gray-600 hover:text-gray-900">
          Pipeline
        </Link>
        <Link href="/preferences" className="text-sm text-gray-600 hover:text-gray-900">
          Preferences
        </Link>
      </div>
    </nav>
  );
}
