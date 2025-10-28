import Sidebar from "@/components/Sidebar";
import Header from "@/components/Header";
import { UserProvider } from "@/contexts/UserContext";

export default function PortalLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="h-screen bg-[#f7f8fa] text-[#111] overflow-hidden">
      <Header />
      <div className="mx-auto max-w-[1600px] h-full">
        <div className="flex h-full">
          <Sidebar key="sidebar-no-logos" />
          <main className="flex-1 h-full overflow-hidden">
            <div className="p-4 md:p-6 h-full">
              <UserProvider>
                {children}
              </UserProvider>
            </div>
          </main>
        </div>
      </div>
    </div>
  );
}